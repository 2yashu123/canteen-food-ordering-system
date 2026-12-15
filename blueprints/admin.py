"""Admin Blueprint: manage users, staff, categories, menu items, slots, coupons, low-stock alerts."""

import os
import secrets
from sqlalchemy import func
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import current_user
from werkzeug.utils import secure_filename

from extensions import db
from models.user import User, Wallet
from models.menu import Category, MenuItem
from models.order import TimeSlot, Order, OrderItem
from models.engagement import Coupon
from patterns.factory import MenuItemFactory
from utils.decorators import role_required
from utils.security import sanitize_text, is_valid_email, is_valid_password, log_audit

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@role_required("admin")
def dashboard():
    """Admin overview with KPI metrics, charts, recent orders, and low-stock alerts."""
    threshold = current_app.config.get("LOW_STOCK_THRESHOLD", 5)
    low_stock_items = MenuItem.query.filter(MenuItem.stock_qty <= threshold).order_by(MenuItem.stock_qty).all()

    valid_orders = Order.query.filter(Order.status != "Cancelled").all()
    total_revenue = round(sum(o.total_amount for o in valid_orders), 2)
    live_orders_count = Order.query.filter(Order.status.in_(["Placed", "Preparing", "Ready"])).count()
    available_items_count = MenuItem.query.filter(
        MenuItem.is_available.is_(True),
        MenuItem.is_sold_out.is_(False),
        MenuItem.stock_qty > 0,
    ).count()

    stats = {
        "users": User.query.count(),
        "students": User.query.filter_by(role="student").count(),
        "staff": User.query.filter_by(role="staff").count(),
        "menu_items": MenuItem.query.count(),
        "available_items": available_items_count,
        "orders_today": len(valid_orders),
        "live_orders": live_orders_count,
        "total_revenue": total_revenue,
        "low_stock_count": len(low_stock_items),
        "active_coupons": Coupon.query.filter_by(is_active=True).count(),
    }

    statuses = ["Placed", "Preparing", "Ready", "Collected", "Cancelled"]
    status_rows = db.session.query(Order.status, func.count(Order.id)).group_by(Order.status).all()
    status_map = {s: int(c) for s, c in status_rows}
    status_counts = [status_map.get(s, 0) for s in statuses]

    cat_rows = (
        db.session.query(Category.name, func.count(MenuItem.id))
        .outerjoin(MenuItem, Category.id == MenuItem.category_id)
        .group_by(Category.id, Category.name)
        .order_by(Category.display_order)
        .all()
    )
    cat_labels = [r[0] for r in cat_rows]
    cat_item_counts = [int(r[1] or 0) for r in cat_rows]

    top_items = (
        db.session.query(MenuItem.name, func.sum(OrderItem.quantity).label("qty"))
        .join(OrderItem, MenuItem.id == OrderItem.menu_item_id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.status != "Cancelled")
        .group_by(MenuItem.id, MenuItem.name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
        .all()
    )

    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(6).all()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        low_stock_items=low_stock_items,
        threshold=threshold,
        statuses=statuses,
        status_counts=status_counts,
        cat_labels=cat_labels,
        cat_item_counts=cat_item_counts,
        top_items=top_items,
        recent_orders=recent_orders,
    )


# --- User & Staff Management ---

@admin_bp.route("/users", methods=["GET", "POST"])
@role_required("admin")
def users():
    """List users and allow creating new Staff or Admin accounts."""
    if request.method == "POST":
        name = sanitize_text(request.form.get("name"), 100)
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        role = request.form.get("role", "staff")

        if role not in ("student", "staff", "admin"):
            flash("Invalid role.", "danger")
            return redirect(url_for("admin.users"))
        if not name or not is_valid_email(email):
            flash("Valid name and email are required.", "danger")
            return redirect(url_for("admin.users"))
        ok, msg = is_valid_password(password)
        if not ok:
            flash(msg, "danger")
            return redirect(url_for("admin.users"))
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return redirect(url_for("admin.users"))

        new_user = User(name=name, email=email, role=role)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.flush()
        db.session.add(Wallet(user_id=new_user.id, balance=0.0))
        db.session.commit()
        log_audit(current_user.id, "CREATE_USER", "User", new_user.id, f"{email} ({role})")
        flash(f"Created {role} account for {name}.", "success")
        return redirect(url_for("admin.users"))

    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=all_users)


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@role_required("admin")
def toggle_user_active(user_id: int):
    """Activate or deactivate a user account."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot deactivate your own account.", "warning")
        return redirect(url_for("admin.users"))

    user.is_active_account = not user.is_active_account
    db.session.commit()
    state = "Activated" if user.is_active_account else "Deactivated"
    log_audit(current_user.id, "TOGGLE_USER_ACTIVE", "User", user.id, f"{user.email}: {state}")
    flash(f"User {user.email} {state.lower()}.", "info")
    return redirect(url_for("admin.users"))


# --- Category Management ---

@admin_bp.route("/categories", methods=["GET", "POST"])
@role_required("admin")
def categories():
    """Create and list menu categories."""
    if request.method == "POST":
        name = sanitize_text(request.form.get("name"), 60)
        description = sanitize_text(request.form.get("description"), 200)
        display_order = request.form.get("display_order", 0, type=int)

        if not name:
            flash("Category name is required.", "danger")
            return redirect(url_for("admin.categories"))
        if Category.query.filter_by(name=name).first():
            flash("Category already exists.", "warning")
            return redirect(url_for("admin.categories"))

        cat = Category(name=name, description=description, display_order=display_order)
        db.session.add(cat)
        db.session.commit()
        log_audit(current_user.id, "CREATE_CATEGORY", "Category", cat.id, name)
        flash(f"Category '{name}' added.", "success")
        return redirect(url_for("admin.categories"))

    all_cats = Category.query.order_by(Category.display_order, Category.name).all()
    return render_template("admin/categories.html", categories=all_cats)


@admin_bp.route("/categories/<int:cat_id>/delete", methods=["POST"])
@role_required("admin")
def delete_category(cat_id: int):
    """Delete an empty category."""
    cat = Category.query.get_or_404(cat_id)
    if cat.items.count() > 0:
        flash("Cannot delete category that still has menu items.", "danger")
        return redirect(url_for("admin.categories"))
    db.session.delete(cat)
    db.session.commit()
    log_audit(current_user.id, "DELETE_CATEGORY", "Category", cat_id, cat.name)
    flash(f"Category '{cat.name}' deleted.", "info")
    return redirect(url_for("admin.categories"))


# --- Menu Item Management (uses Factory Pattern) ---

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB


def _save_menu_image(file_storage) -> str | None:
    """Validate and save an uploaded menu image to static/img/. Returns filename or None."""
    if not file_storage or not file_storage.filename:
        return None

    safe_name = secure_filename(file_storage.filename)
    if "." not in safe_name:
        raise ValueError("Invalid image file name.")
    ext = safe_name.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Only JPG, PNG, and WEBP images are allowed.")

    file_storage.stream.seek(0, os.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size > MAX_IMAGE_BYTES:
        raise ValueError("Image size must be under 2 MB.")

    img_dir = os.path.join(current_app.root_path, "static", "img")
    os.makedirs(img_dir, exist_ok=True)
    final_name = f"{secrets.token_hex(4)}_{safe_name}"
    file_storage.save(os.path.join(img_dir, final_name))
    return final_name


@admin_bp.route("/menu-items", methods=["GET", "POST"])
@role_required("admin")
def menu_items():
    """Create and manage menu items using MenuItemFactory."""
    cats = Category.query.order_by(Category.display_order, Category.name).all()
    if request.method == "POST":
        name = sanitize_text(request.form.get("name"), 100)
        category_id = request.form.get("category_id", type=int)
        price = request.form.get("price", type=float)
        stock_qty = request.form.get("stock_qty", 20, type=int)
        item_type = request.form.get("item_type", "regular")
        description = sanitize_text(request.form.get("description"), 300)
        image_filename = sanitize_text(request.form.get("image_filename"), 200) or "default-dish.jpg"

        if not name or not category_id or price is None or price <= 0:
            flash("Name, category, and positive price are required.", "danger")
            return redirect(url_for("admin.menu_items"))

        try:
            uploaded = _save_menu_image(request.files.get("image_file"))
            if uploaded:
                image_filename = uploaded
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("admin.menu_items"))

        item = MenuItemFactory.create_item(
            item_type=item_type,
            category_id=category_id,
            name=name,
            price=price,
            description=description,
            image_filename=image_filename,
            stock_qty=max(0, stock_qty),
        )
        db.session.add(item)
        db.session.commit()
        log_audit(current_user.id, "CREATE_MENU_ITEM", "MenuItem", item.id, f"{name} (Rs.{price:.2f})")
        flash(f"Menu item '{name}' added.", "success")
        return redirect(url_for("admin.menu_items"))

    items = MenuItem.query.order_by(MenuItem.category_id, MenuItem.name).all()
    return render_template(
        "admin/menu_items.html",
        items=items,
        categories=cats,
        item_types=MenuItemFactory.supported_types(),
    )


@admin_bp.route("/menu-items/<int:item_id>/edit", methods=["POST"])
@role_required("admin")
def edit_menu_item(item_id: int):
    """Edit an existing menu item and optionally replace its image."""
    item = MenuItem.query.get_or_404(item_id)
    name = sanitize_text(request.form.get("name"), 100)
    category_id = request.form.get("category_id", type=int)
    price = request.form.get("price", type=float)
    stock_qty = request.form.get("stock_qty", type=int)
    description = sanitize_text(request.form.get("description"), 300)

    if not name or not category_id or price is None or price <= 0:
        flash("Name, category, and positive price are required.", "danger")
        return redirect(url_for("admin.menu_items"))

    try:
        uploaded = _save_menu_image(request.files.get("image_file"))
        if uploaded:
            item.image_filename = uploaded
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("admin.menu_items"))

    item.name = name
    item.category_id = category_id
    item.price = round(float(price), 2)
    item.description = description
    if stock_qty is not None and stock_qty >= 0:
        item.stock_qty = stock_qty
        item.is_sold_out = stock_qty == 0

    db.session.commit()
    log_audit(current_user.id, "EDIT_MENU_ITEM", "MenuItem", item.id, f"{item.name} (Rs.{item.price:.2f})")
    flash(f"Updated '{item.name}'.", "success")
    return redirect(url_for("admin.menu_items"))


@admin_bp.route("/menu-items/<int:item_id>/update-stock", methods=["POST"])
@role_required("admin")
def update_item_stock(item_id: int):
    """Restock or toggle availability of a menu item."""
    item = MenuItem.query.get_or_404(item_id)
    stock_qty = request.form.get("stock_qty", type=int)
    if stock_qty is not None and stock_qty >= 0:
        item.stock_qty = stock_qty
        item.is_sold_out = stock_qty == 0
    if "is_available" in request.form:
        item.is_available = request.form.get("is_available") == "1"
    db.session.commit()
    log_audit(current_user.id, "UPDATE_MENU_STOCK", "MenuItem", item.id, f"{item.name} qty={item.stock_qty}")
    flash(f"Updated '{item.name}' stock to {item.stock_qty}.", "success")
    return redirect(url_for("admin.menu_items"))


@admin_bp.route("/menu-items/<int:item_id>/delete", methods=["POST"])
@role_required("admin")
def delete_menu_item(item_id: int):
    """Delete a menu item if not referenced by existing orders, otherwise hide it."""
    item = MenuItem.query.get_or_404(item_id)
    if item.order_items.count() > 0:
        item.is_available = False
        db.session.commit()
        log_audit(current_user.id, "HIDE_MENU_ITEM", "MenuItem", item.id, item.name)
        flash(f"'{item.name}' has past orders so it was marked unavailable instead of deleted.", "info")
    else:
        db.session.delete(item)
        db.session.commit()
        log_audit(current_user.id, "DELETE_MENU_ITEM", "MenuItem", item_id, item.name)
        flash(f"'{item.name}' deleted.", "info")
    return redirect(url_for("admin.menu_items"))


# --- Pickup Time Slots ---

@admin_bp.route("/slots", methods=["GET", "POST"])
@role_required("admin")
def slots():
    """Manage pickup time slots and their capacities."""
    if request.method == "POST":
        label = sanitize_text(request.form.get("label"), 60)
        start_time = sanitize_text(request.form.get("start_time"), 10)
        end_time = sanitize_text(request.form.get("end_time"), 10)
        max_capacity = request.form.get("max_capacity", 15, type=int)

        if not label or not start_time or not end_time or max_capacity < 1:
            flash("All slot fields and positive capacity are required.", "danger")
            return redirect(url_for("admin.slots"))

        slot = TimeSlot(label=label, start_time=start_time, end_time=end_time, max_capacity=max_capacity)
        db.session.add(slot)
        db.session.commit()
        log_audit(current_user.id, "CREATE_SLOT", "TimeSlot", slot.id, f"{label} (cap={max_capacity})")
        flash(f"Time slot '{label}' created.", "success")
        return redirect(url_for("admin.slots"))

    all_slots = TimeSlot.query.order_by(TimeSlot.start_time).all()
    return render_template("admin/slots.html", slots=all_slots)


@admin_bp.route("/slots/<int:slot_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_slot(slot_id: int):
    slot = TimeSlot.query.get_or_404(slot_id)
    slot.is_active = not slot.is_active
    db.session.commit()
    log_audit(current_user.id, "TOGGLE_SLOT", "TimeSlot", slot.id, f"{slot.label} active={slot.is_active}")
    flash(f"Slot '{slot.label}' updated.", "info")
    return redirect(url_for("admin.slots"))


# --- Coupons (Tier 2) ---

@admin_bp.route("/coupons", methods=["GET", "POST"])
@role_required("admin")
def coupons():
    """Create and toggle discount coupons."""
    if request.method == "POST":
        code = sanitize_text(request.form.get("code"), 30).upper()
        discount_type = request.form.get("discount_type", "percentage")
        discount_value = request.form.get("discount_value", type=float)
        min_order_amount = request.form.get("min_order_amount", 0.0, type=float)

        if not code or discount_value is None or discount_value <= 0:
            flash("Coupon code and positive discount value are required.", "danger")
            return redirect(url_for("admin.coupons"))
        if discount_type not in ("percentage", "flat", "student_special"):
            flash("Invalid discount type.", "danger")
            return redirect(url_for("admin.coupons"))
        if Coupon.query.filter_by(code=code).first():
            flash("Coupon code already exists.", "warning")
            return redirect(url_for("admin.coupons"))

        coupon = Coupon(
            code=code,
            discount_type=discount_type,
            discount_value=discount_value,
            min_order_amount=max(0.0, min_order_amount or 0.0),
        )
        db.session.add(coupon)
        db.session.commit()
        log_audit(current_user.id, "CREATE_COUPON", "Coupon", coupon.id, f"{code} ({discount_type})")
        flash(f"Coupon '{code}' created.", "success")
        return redirect(url_for("admin.coupons"))

    all_coupons = Coupon.query.order_by(Coupon.id.desc()).all()
    return render_template("admin/coupons.html", coupons=all_coupons)


@admin_bp.route("/coupons/<int:coupon_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_coupon(coupon_id: int):
    coupon = Coupon.query.get_or_404(coupon_id)
    coupon.is_active = not coupon.is_active
    db.session.commit()
    log_audit(current_user.id, "TOGGLE_COUPON", "Coupon", coupon.id, f"{coupon.code} active={coupon.is_active}")
    flash(f"Coupon '{coupon.code}' updated.", "info")
    return redirect(url_for("admin.coupons"))
