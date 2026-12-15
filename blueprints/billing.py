"""Billing Blueprint: itemised invoice, printable bill, QR pickup token, and student wallet."""

import io
import qrcode
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, jsonify
from flask_login import login_required, current_user

from extensions import db
from models.order import Order
from models.user import Wallet, utcnow
from utils.decorators import role_required
from utils.security import log_audit

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")


@billing_bp.route("/invoice/<int:order_id>")
@login_required
def invoice(order_id: int):
    """Render an itemised, printable bill with tax and pickup QR code."""
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.has_role("staff", "admin"):
        flash("You are not authorized to view this invoice.", "danger")
        return redirect(url_for("menu.index"))
    return render_template("billing/invoice.html", order=order)


@billing_bp.route("/qr/<int:order_id>")
@login_required
def order_qr(order_id: int):
    """Generate a PNG QR code encoding the order token and total for counter pickup."""
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.has_role("staff", "admin"):
        return ("Forbidden", 403)

    payload = f"CANTEEN|TOKEN:{order.token_number}|USER:{order.user.name}|TOTAL:{order.total_amount:.2f}"
    img = qrcode.make(payload)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@billing_bp.route("/mark-paid/<int:order_id>", methods=["POST"])
@role_required("staff", "admin")
def mark_paid(order_id: int):
    """Staff/Admin action to mark a Pay-at-Counter payment as Paid."""
    order = Order.query.get_or_404(order_id)
    if order.payment:
        order.payment.status = "Paid"
        order.payment.paid_at = utcnow()
        db.session.commit()
        log_audit(current_user.id, "MARK_PAYMENT_PAID", "Order", order.id, f"Token {order.token_number}")
        flash(f"Payment for {order.token_number} marked as Paid.", "success")
    return redirect(request.referrer or url_for("billing.invoice", order_id=order.id))


@billing_bp.route("/wallet", methods=["GET", "POST"])
@login_required
def wallet():
    """View student wallet balance and perform simulated top-up (Tier 2)."""
    user_wallet = current_user.wallet
    if not user_wallet:
        user_wallet = Wallet(user_id=current_user.id, balance=0.0)
        db.session.add(user_wallet)
        db.session.commit()

    if request.method == "POST":
        amount = request.form.get("amount", type=float)
        if not amount or amount <= 0 or amount > 5000:
            flash("Top-up amount must be between Rs. 1 and Rs. 5000.", "danger")
            return redirect(url_for("billing.wallet"))

        user_wallet.credit(amount)
        db.session.commit()
        flash(f"Simulated top-up of Rs. {amount:.2f} successful!", "success")
        return redirect(url_for("billing.wallet"))

    return render_template("billing/wallet.html", wallet=user_wallet)


@billing_bp.route("/api/wallet/topup", methods=["POST"])
@login_required
def api_wallet_topup():
    """AJAX endpoint to top up the student wallet from a modal."""
    data = request.get_json(silent=True) or {}
    try:
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid top-up amount."}), 400

    if amount <= 0 or amount > 5000:
        return jsonify({"error": "Top-up amount must be between Rs. 1 and Rs. 5000."}), 400

    user_wallet = current_user.wallet
    if not user_wallet:
        user_wallet = Wallet(user_id=current_user.id, balance=0.0)
        db.session.add(user_wallet)
        db.session.flush()

    user_wallet.credit(amount)
    db.session.commit()
    return jsonify(
        {
            "balance": user_wallet.balance,
            "message": f"Added Rs. {amount:.2f} to your wallet!",
        }
    )
