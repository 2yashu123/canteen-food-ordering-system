"""Cart & Orders Blueprint: cart management, checkout, slots, tracking, cancel, reorder, staff queue."""

import secrets
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify
from flask_login import login_required, current_user

from extensions import db
from models.menu import MenuItem
from models.order import TimeSlot, Order, OrderItem, Payment
from models.engagement import Coupon, Feedback, Notification
from models.user import Wallet, utcnow
from patterns.strategy import BillingCalculator, StandardTaxStrategy, get_discount_strategy
from patterns.observer import notify_order_event
from utils.decorators import role_required
from utils.security import sanitize_text, log_audit

cart_orders_bp = Blueprint("cart_orders", __name__)


def _get_cart() -> dict[str, int]:
    """Return session cart mapping {str(item_id): qty}."""
    return session.get("cart", {})


def _save_cart(cart: dict[str, int]) -> None:
    session["cart"] = cart
    session.modified = True


def _build_cart_items(cart: dict[str, int]) -> tuple[list[dict], float]:
    """Hydrate cart item IDs into MenuItem objects and compute subtotal."""
    items = []
    subtotal = 0.0
    for item_id_str, qty in cart.items():
        menu_item = db.session.get(MenuItem, int(item_id_str))
        if menu_item and qty > 0:
            line_total = round(menu_item.price * qty, 2)
            subtotal += line_total
            items.append({"item": menu_item, "qty": qty, "line_total": line_total})
    return items, round(subtotal, 2)


def _generate_token_number() -> str:
    """Generate a short, unique human-friendly pickup token like CAN-4821."""
    date_part = datetime.now(timezone.utc).strftime("%m%d")
    for _ in range(10):
        rand_part = secrets.randbelow(9000) + 1000
        token = f"CAN-{date_part}-{rand_part}"
        if not Order.query.filter_by(token_number=token).first():
            return token
    return f"CAN-{date_part}-{secrets.token_hex(3).upper()}"


@cart_orders_bp.route("/cart")
@login_required
def view_cart():
    """Display items currently in the user's cart."""
    cart = _get_cart()
    cart_items, subtotal = _build_cart_items(cart)
    tax_rate = current_app.config.get("DEFAULT_TAX_RATE", 0.05)
    est_tax = round(subtotal * tax_rate, 2)
    est_total = round(subtotal + est_tax, 2)
    return render_template(
        "cart_orders/cart.html",
        cart_items=cart_items,
        subtotal=subtotal,
        est_tax=est_tax,
        est_total=est_total,
    )


@cart_orders_bp.route("/cart/add/<int:item_id>", methods=["POST"])
@login_required
def add_to_cart(item_id: int):
    """Add an orderable menu item to the session cart."""
    item = MenuItem.query.get_or_404(item_id)
    qty = request.form.get("quantity", 1, type=int)
    if qty < 1 or qty > 20:
        flash("Quantity must be between 1 and 20.", "warning")
        return redirect(request.referrer or url_for("menu.index"))

    if not item.is_orderable:
        flash(f"'{item.name}' is currently unavailable or sold out.", "danger")
        return redirect(request.referrer or url_for("menu.index"))

    cart = _get_cart()
    key = str(item.id)
    new_qty = cart.get(key, 0) + qty
    if new_qty > item.stock_qty:
        flash(f"Only {item.stock_qty} unit(s) of '{item.name}' available in stock.", "warning")
        return redirect(request.referrer or url_for("menu.index"))

    cart[key] = new_qty
    _save_cart(cart)
    flash(f"Added {qty} x '{item.name}' to your cart.", "success")
    return redirect(request.referrer or url_for("menu.index"))


@cart_orders_bp.route("/cart/update/<int:item_id>", methods=["POST"])
@login_required
def update_cart(item_id: int):
    """Update quantity of an item in the cart (or remove if qty <= 0)."""
    item = MenuItem.query.get_or_404(item_id)
    qty = request.form.get("quantity", 0, type=int)
    cart = _get_cart()
    key = str(item_id)

    if qty <= 0:
        cart.pop(key, None)
        flash(f"Removed '{item.name}' from cart.", "info")
    elif qty > item.stock_qty:
        flash(f"Only {item.stock_qty} unit(s) of '{item.name}' in stock.", "warning")
    else:
        cart[key] = min(qty, 20)
        flash(f"Updated '{item.name}' quantity to {cart[key]}.", "success")

    _save_cart(cart)
    return redirect(url_for("cart_orders.view_cart"))


@cart_orders_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id: int):
    """Remove an item from the cart."""
    cart = _get_cart()
    cart.pop(str(item_id), None)
    _save_cart(cart)
    flash("Item removed from cart.", "info")
    return redirect(url_for("cart_orders.view_cart"))


@cart_orders_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """Select pickup time slot, optional coupon, payment method, and place order."""
    cart = _get_cart()
    cart_items, subtotal = _build_cart_items(cart)
    if not cart_items:
        flash("Your cart is empty. Add items before checking out.", "warning")
        return redirect(url_for("menu.index"))

    slots = TimeSlot.query.filter_by(is_active=True).order_by(TimeSlot.start_time).all()
    tax_rate = current_app.config.get("DEFAULT_TAX_RATE", 0.05)

    if request.method == "POST":
        slot_id = request.form.get("slot_id", type=int)
        payment_method = request.form.get("payment_method", "counter")
        coupon_code = sanitize_text(request.form.get("coupon_code"), 30).upper()
        notes = sanitize_text(request.form.get("notes"), 250)

        slot = db.session.get(TimeSlot, slot_id) if slot_id else None
        checkout_ctx = dict(cart_items=cart_items, subtotal=subtotal, slots=slots, tax_rate=tax_rate)
        if not slot or not slot.is_active:
            flash("Please select a valid pickup time slot.", "danger")
            return render_template("cart_orders/checkout.html", **checkout_ctx)

        if slot.is_full:
            flash(f"Time slot '{slot.label}' is full. Please choose another slot.", "danger")
            return render_template("cart_orders/checkout.html", **checkout_ctx)

        if payment_method not in ("counter", "wallet"):
            flash("Invalid payment method selected.", "danger")
            return render_template("cart_orders/checkout.html", **checkout_ctx)

        # Verify stock availability again at checkout time
        for entry in cart_items:
            m_item = entry["item"]
            if not m_item.is_orderable or entry["qty"] > m_item.stock_qty:
                flash(f"'{m_item.name}' does not have enough stock ({m_item.stock_qty} left).", "danger")
                return redirect(url_for("cart_orders.view_cart"))

        # Evaluate coupon via Strategy pattern
        coupon = None
        if coupon_code:
            coupon = Coupon.query.filter_by(code=coupon_code).first()
            if not coupon:
                flash(f"Coupon '{coupon_code}' not found.", "danger")
                return render_template("cart_orders/checkout.html", **checkout_ctx)
            ok, msg = coupon.is_valid_for(subtotal)
            if not ok:
                flash(msg, "danger")
                return render_template("cart_orders/checkout.html", **checkout_ctx)

        calculator = BillingCalculator(
            discount_strategy=get_discount_strategy(coupon),
            tax_strategy=StandardTaxStrategy(tax_rate),
        )
        totals = calculator.compute(subtotal)

        # Handle wallet debit if paying via Wallet
        wallet = current_user.wallet
        if payment_method == "wallet":
            if not wallet:
                wallet = Wallet(user_id=current_user.id, balance=0.0)
                db.session.add(wallet)
                db.session.flush()
            if wallet.balance < totals["total"]:
                flash(
                    f"Insufficient wallet balance (Rs. {wallet.balance:.2f}). Need Rs. {totals['total']:.2f}.",
                    "danger",
                )
                return render_template("cart_orders/checkout.html", **checkout_ctx)
            wallet.debit(totals["total"])

        # Create Order
        order = Order(
            token_number=_generate_token_number(),
            user_id=current_user.id,
            slot_id=slot.id,
            coupon_id=coupon.id if coupon else None,
            status="Placed",
            subtotal=totals["subtotal"],
            discount_amount=totals["discount"],
            tax_amount=totals["tax"],
            total_amount=totals["total"],
            notes=notes,
        )
        db.session.add(order)
        db.session.flush()

        # Create OrderItems and deduct stock
        for entry in cart_items:
            m_item = entry["item"]
            qty = entry["qty"]
            db.session.add(
                OrderItem(
                    order_id=order.id,
                    menu_item_id=m_item.id,
                    quantity=qty,
                    unit_price=m_item.price,
                    line_total=entry["line_total"],
                )
            )
            m_item.stock_qty -= qty
            if m_item.stock_qty <= 0:
                m_item.stock_qty = 0
                m_item.is_sold_out = True

        # Create Payment record
        payment = Payment(
            order_id=order.id,
            method=payment_method,
            status="Paid" if payment_method == "wallet" else "Pending",
            amount=totals["total"],
            paid_at=utcnow() if payment_method == "wallet" else None,
        )
        db.session.add(payment)

        # Notify via Observer pattern
        order.slot = slot
        notify_order_event(order, "Placed")

        db.session.commit()
        session.pop("cart", None)

        flash(f"Order {order.token_number} placed successfully!", "success")
        return redirect(url_for("cart_orders.order_detail", order_id=order.id, placed=1))

    return render_template(
        "cart_orders/checkout.html",
        cart_items=cart_items,
        subtotal=subtotal,
        slots=slots,
        tax_rate=tax_rate,
    )


@cart_orders_bp.route("/orders")
@login_required
def my_orders():
    """List orders placed by the current user."""
    orders = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return render_template("cart_orders/my_orders.html", orders=orders)


@cart_orders_bp.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id: int):
    """View order details, status timeline, QR token, and feedback form."""
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.has_role("staff", "admin"):
        flash("You are not authorized to view this order.", "danger")
        return redirect(url_for("menu.index"))
    return render_template("cart_orders/order_detail.html", order=order)


@cart_orders_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id: int):
    """Cancel an order only while its status is 'Placed' (Tier 2)."""
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.has_role("admin"):
        flash("You are not authorized to cancel this order.", "danger")
        return redirect(url_for("cart_orders.my_orders"))

    if not order.can_cancel:
        flash(f"Order {order.token_number} cannot be cancelled (current status: {order.status}).", "danger")
        return redirect(url_for("cart_orders.order_detail", order_id=order.id))

    order.status = "Cancelled"
    # Restore stock
    for oi in order.items:
        oi.menu_item.stock_qty += oi.quantity
        if oi.menu_item.stock_qty > 0:
            oi.menu_item.is_sold_out = False

    # Refund wallet if paid via wallet
    if order.payment and order.payment.method == "wallet" and order.payment.status == "Paid":
        if order.user.wallet:
            order.user.wallet.credit(order.payment.amount)
        order.payment.status = "Refunded"

    notify_order_event(order, "Cancelled")
    db.session.commit()
    flash(f"Order {order.token_number} has been cancelled.", "info")
    return redirect(url_for("cart_orders.order_detail", order_id=order.id))


@cart_orders_bp.route("/orders/<int:order_id>/reorder", methods=["POST"])
@login_required
def reorder(order_id: int):
    """Populate the session cart with available items from a previous order (Tier 2)."""
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash("You can only reorder your own orders.", "danger")
        return redirect(url_for("cart_orders.my_orders"))

    cart = _get_cart()
    added = 0
    for oi in order.items:
        if oi.menu_item.is_orderable:
            qty = min(oi.quantity, oi.menu_item.stock_qty)
            cart[str(oi.menu_item_id)] = min(20, cart.get(str(oi.menu_item_id), 0) + qty)
            added += 1

    _save_cart(cart)
    if added:
        flash(f"Added {added} item(s) from order {order.token_number} to your cart.", "success")
    else:
        flash("None of the items from that order are currently available.", "warning")
    return redirect(url_for("cart_orders.view_cart"))


@cart_orders_bp.route("/orders/<int:order_id>/feedback", methods=["POST"])
@login_required
def submit_feedback(order_id: int):
    """Submit rating (1-5) and comment on a Collected order (Tier 2)."""
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash("You can only rate your own orders.", "danger")
        return redirect(url_for("cart_orders.my_orders"))

    if order.status != "Collected":
        flash("Feedback can only be submitted after the order is Collected.", "warning")
        return redirect(url_for("cart_orders.order_detail", order_id=order.id))

    if order.feedback:
        flash("You have already submitted feedback for this order.", "info")
        return redirect(url_for("cart_orders.order_detail", order_id=order.id))

    rating = request.form.get("rating", type=int)
    comment = sanitize_text(request.form.get("comment"), 400)
    if not rating or rating < 1 or rating > 5:
        flash("Please choose a rating between 1 and 5.", "danger")
        return redirect(url_for("cart_orders.order_detail", order_id=order.id))

    db.session.add(Feedback(order_id=order.id, user_id=current_user.id, rating=rating, comment=comment))
    db.session.commit()
    flash("Thank you for your feedback!", "success")
    return redirect(url_for("cart_orders.order_detail", order_id=order.id))


@cart_orders_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_notifications_read():
    """Mark all unread notifications for current user as read."""
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(request.referrer or url_for("menu.index"))


# --- Staff Kitchen Queue & Status Management ---

@cart_orders_bp.route("/staff/dashboard")
@role_required("staff", "admin")
def staff_dashboard():
    """Staff dashboard showing active orders and menu stock quick-toggle."""
    status_filter = request.args.get("status", "active")
    orders_query = Order.query

    if status_filter == "active":
        orders_query = orders_query.filter(Order.status.in_(["Placed", "Preparing", "Ready"]))
    elif status_filter in Order.VALID_STATUSES:
        orders_query = orders_query.filter_by(status=status_filter)

    orders = orders_query.order_by(Order.created_at.asc()).all()
    menu_items = MenuItem.query.order_by(MenuItem.name).all()
    return render_template(
        "cart_orders/staff_dashboard.html",
        orders=orders,
        menu_items=menu_items,
        status_filter=status_filter,
    )


@cart_orders_bp.route("/staff/orders/<int:order_id>/status", methods=["POST"])
@role_required("staff", "admin")
def update_order_status(order_id: int):
    """Advance order status: Placed -> Preparing -> Ready -> Collected."""
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get("status", "")

    if not order.can_transition_to(new_status):
        flash(f"Invalid transition from '{order.status}' to '{new_status}'.", "danger")
        return redirect(url_for("cart_orders.staff_dashboard"))

    old_status = order.status
    order.status = new_status

    # If Collected and counter payment is still pending, mark it Paid
    if new_status == "Collected" and order.payment and order.payment.status == "Pending":
        order.payment.status = "Paid"
        order.payment.paid_at = utcnow()

    notify_order_event(order, new_status)
    db.session.commit()
    log_audit(
        current_user.id,
        "UPDATE_ORDER_STATUS",
        "Order",
        order.id,
        f"{order.token_number}: {old_status} -> {new_status}",
    )
    flash(f"Order {order.token_number} moved to '{new_status}'.", "success")
    return redirect(request.referrer or url_for("cart_orders.staff_dashboard"))


@cart_orders_bp.route("/staff/menu/<int:item_id>/toggle-sold-out", methods=["POST"])
@role_required("staff", "admin")
def toggle_sold_out(item_id: int):
    """Staff quick toggle to mark an item sold out or back in stock (Tier 2)."""
    item = MenuItem.query.get_or_404(item_id)
    item.is_sold_out = not item.is_sold_out
    if not item.is_sold_out and item.stock_qty == 0:
        item.stock_qty = 10
    db.session.commit()
    state = "Sold Out" if item.is_sold_out else "In Stock"
    log_audit(current_user.id, "TOGGLE_SOLD_OUT", "MenuItem", item.id, f"{item.name} -> {state}")
    flash(f"'{item.name}' marked as {state}.", "info")
    return redirect(url_for("cart_orders.staff_dashboard"))


# --- JSON API Endpoints for Interactive Cart, Coupons, Tracking & Staff Kanban ---

def _cart_summary_payload():
    cart = _get_cart()
    cart_items, subtotal = _build_cart_items(cart)
    tax_rate = current_app.config.get("DEFAULT_TAX_RATE", 0.05)
    tax = round(subtotal * tax_rate, 2)
    total = round(subtotal + tax, 2)
    return {
        "items": [
            {
                "id": e["item"].id,
                "name": e["item"].name,
                "price": e["item"].price,
                "qty": e["qty"],
                "max_qty": e["item"].stock_qty,
                "line_total": e["line_total"],
                "image_url": url_for("static", filename=f"img/{e['item'].image_filename}"),
                "emoji": e["item"].emoji,
            }
            for e in cart_items
        ],
        "count": sum(e["qty"] for e in cart_items),
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
    }


@cart_orders_bp.route("/api/cart")
@login_required
def api_cart():
    return jsonify(_cart_summary_payload())


@cart_orders_bp.route("/api/cart/add/<int:item_id>", methods=["POST"])
@login_required
def api_add_to_cart(item_id: int):
    item = MenuItem.query.get_or_404(item_id)
    data = request.get_json(silent=True) or {}
    qty = int(data.get("quantity", 1))
    if qty < 1 or qty > 20:
        return jsonify({"error": "Quantity must be between 1 and 20."}), 400
    if not item.is_orderable:
        return jsonify({"error": f"'{item.name}' is currently sold out."}), 400

    cart = _get_cart()
    key = str(item.id)
    new_qty = cart.get(key, 0) + qty
    if new_qty > item.stock_qty:
        return jsonify({"error": f"Only {item.stock_qty} unit(s) of '{item.name}' in stock."}), 400

    cart[key] = new_qty
    _save_cart(cart)
    payload = _cart_summary_payload()
    payload["item_name"] = item.name
    payload["new_qty"] = new_qty
    return jsonify(payload)


@cart_orders_bp.route("/api/cart/update/<int:item_id>", methods=["POST"])
@login_required
def api_update_cart(item_id: int):
    item = MenuItem.query.get_or_404(item_id)
    data = request.get_json(silent=True) or {}
    qty = int(data.get("quantity", 0))
    cart = _get_cart()
    key = str(item_id)

    if qty <= 0:
        cart.pop(key, None)
    elif qty > item.stock_qty:
        return jsonify({"error": f"Only {item.stock_qty} unit(s) of '{item.name}' in stock."}), 400
    else:
        cart[key] = min(qty, 20)

    _save_cart(cart)
    return jsonify(_cart_summary_payload())


@cart_orders_bp.route("/api/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def api_remove_cart(item_id: int):
    cart = _get_cart()
    cart.pop(str(item_id), None)
    _save_cart(cart)
    return jsonify(_cart_summary_payload())


@cart_orders_bp.route("/api/coupon/validate", methods=["POST"])
@login_required
def api_validate_coupon():
    data = request.get_json(silent=True) or {}
    code = sanitize_text(data.get("code"), 30).upper()
    _, subtotal = _build_cart_items(_get_cart())
    tax_rate = current_app.config.get("DEFAULT_TAX_RATE", 0.05)

    if not code:
        calc = BillingCalculator(get_discount_strategy(None), StandardTaxStrategy(tax_rate))
        return jsonify({"valid": False, "message": "", **calc.compute(subtotal)})

    coupon = Coupon.query.filter_by(code=code).first()
    if not coupon:
        return jsonify({"valid": False, "message": f"Coupon '{code}' not found."}), 404

    ok, msg = coupon.is_valid_for(subtotal)
    if not ok:
        return jsonify({"valid": False, "message": msg}), 400

    calc = BillingCalculator(get_discount_strategy(coupon), StandardTaxStrategy(tax_rate))
    totals = calc.compute(subtotal)
    return jsonify({"valid": True, "message": f"Coupon {code} applied!", **totals})


@cart_orders_bp.route("/api/orders/<int:order_id>/status")
@login_required
def api_order_status(order_id: int):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.has_role("staff", "admin"):
        return jsonify({"error": "Forbidden"}), 403
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify(
        {
            "id": order.id,
            "token_number": order.token_number,
            "status": order.status,
            "can_cancel": order.can_cancel,
            "payment_status": order.payment.status if order.payment else "Pending",
            "unread_notifications": unread_count,
        }
    )


@cart_orders_bp.route("/api/staff/orders")
@role_required("staff", "admin")
def api_staff_orders():
    orders = (
        Order.query.filter(Order.status.in_(["Placed", "Preparing", "Ready", "Collected"]))
        .order_by(Order.created_at.asc())
        .all()
    )
    return jsonify(
        {
            "orders": [
                {
                    "id": o.id,
                    "token_number": o.token_number,
                    "student": o.user.name,
                    "slot": o.slot.label,
                    "status": o.status,
                    "total_amount": o.total_amount,
                    "payment_status": o.payment.status if o.payment else "Pending",
                    "items": [{"name": oi.menu_item.name, "qty": oi.quantity} for oi in o.items],
                }
                for o in orders
            ]
        }
    )


@cart_orders_bp.route("/api/staff/orders/<int:order_id>/status", methods=["POST"])
@role_required("staff", "admin")
def api_staff_update_status(order_id: int):
    order = Order.query.get_or_404(order_id)
    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "")
    if not order.can_transition_to(new_status):
        return jsonify({"error": f"Invalid transition from '{order.status}' to '{new_status}'."}), 400

    old_status = order.status
    order.status = new_status
    if new_status == "Collected" and order.payment and order.payment.status == "Pending":
        order.payment.status = "Paid"
        order.payment.paid_at = utcnow()

    notify_order_event(order, new_status)
    db.session.commit()
    log_audit(
        current_user.id,
        "UPDATE_ORDER_STATUS",
        "Order",
        order.id,
        f"{order.token_number}: {old_status} -> {new_status}",
    )
    return jsonify({"ok": True, "status": new_status, "token_number": order.token_number})


@cart_orders_bp.route("/api/staff/menu/<int:item_id>/toggle-sold-out", methods=["POST"])
@role_required("staff", "admin")
def api_toggle_sold_out(item_id: int):
    item = MenuItem.query.get_or_404(item_id)
    item.is_sold_out = not item.is_sold_out
    if not item.is_sold_out and item.stock_qty == 0:
        item.stock_qty = 10
    db.session.commit()
    state = "Sold Out" if item.is_sold_out else "In Stock"
    log_audit(current_user.id, "TOGGLE_SOLD_OUT", "MenuItem", item.id, f"{item.name} -> {state}")
    return jsonify({"is_sold_out": item.is_sold_out, "stock_qty": item.stock_qty, "name": item.name})
