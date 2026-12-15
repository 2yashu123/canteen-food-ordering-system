"""Reports Blueprint: admin analytics (Chart.js + JSON date filter), CSV export, and audit logs."""

import csv
import io
from datetime import timedelta
from sqlalchemy import func
from flask import Blueprint, render_template, Response, request, jsonify
from extensions import db
from models.order import Order, OrderItem, TimeSlot, Payment
from models.menu import Category, MenuItem
from models.engagement import AuditLog
from models.user import utcnow
from utils.decorators import role_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _compute_analytics(days: str = "all"):
    """Compute revenue, top items, category sales, payment split, and peak hours."""
    base_filter = [Order.status != "Cancelled"]
    if days in ("1", "7", "30"):
        cutoff = utcnow() - timedelta(days=int(days))
        base_filter.append(Order.created_at >= cutoff)

    valid_orders = Order.query.filter(*base_filter).all()
    total_revenue = round(sum(o.total_amount for o in valid_orders), 2)
    total_orders = len(valid_orders)
    avg_order_value = round(total_revenue / total_orders, 2) if total_orders else 0.0

    daily_rows = (
        db.session.query(
            func.date(Order.created_at).label("day"),
            func.sum(Order.total_amount).label("revenue"),
        )
        .filter(*base_filter)
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )

    top_items = (
        db.session.query(
            MenuItem.name,
            func.sum(OrderItem.quantity).label("qty_sold"),
        )
        .join(OrderItem, MenuItem.id == OrderItem.menu_item_id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(*base_filter)
        .group_by(MenuItem.id, MenuItem.name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(8)
        .all()
    )

    slot_stats = (
        db.session.query(
            TimeSlot.label,
            func.count(Order.id).label("order_count"),
        )
        .join(Order, TimeSlot.id == Order.slot_id)
        .filter(*base_filter)
        .group_by(TimeSlot.id, TimeSlot.label)
        .order_by(TimeSlot.start_time)
        .all()
    )

    category_rows = (
        db.session.query(
            Category.name,
            func.sum(OrderItem.line_total).label("rev"),
        )
        .join(MenuItem, Category.id == MenuItem.category_id)
        .join(OrderItem, MenuItem.id == OrderItem.menu_item_id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(*base_filter)
        .group_by(Category.id, Category.name)
        .order_by(func.sum(OrderItem.line_total).desc())
        .all()
    )

    payment_rows = (
        db.session.query(
            Payment.method,
            func.count(Payment.id).label("cnt"),
        )
        .join(Order, Order.id == Payment.order_id)
        .filter(*base_filter)
        .group_by(Payment.method)
        .all()
    )

    top_item_name = top_items[0].name if top_items else "N/A"
    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "avg_order_value": avg_order_value,
        "top_item_name": top_item_name,
        "daily_labels": [str(r.day) for r in daily_rows],
        "daily_revenue": [round(float(r.revenue or 0), 2) for r in daily_rows],
        "top_item_names": [r.name for r in top_items],
        "top_item_qtys": [int(r.qty_sold or 0) for r in top_items],
        "slot_labels": [r.label for r in slot_stats],
        "slot_counts": [int(r.order_count or 0) for r in slot_stats],
        "category_labels": [r.name for r in category_rows],
        "category_revenue": [round(float(r.rev or 0), 2) for r in category_rows],
        "payment_labels": [r.method.capitalize() for r in payment_rows],
        "payment_counts": [int(r.cnt or 0) for r in payment_rows],
    }


@reports_bp.route("/")
@role_required("admin")
def dashboard():
    """Render sales analytics, top items, and peak pickup hours with Chart.js."""
    data = _compute_analytics("all")
    return render_template("reports/dashboard.html", **data)


@reports_bp.route("/api/data")
@role_required("admin")
def api_data():
    """JSON endpoint for date-range chart filtering without reload."""
    days = request.args.get("days", "all")
    return jsonify(_compute_analytics(days))


@reports_bp.route("/export-csv")
@role_required("admin")
def export_csv():
    """Export all orders as a downloadable CSV report."""
    orders = Order.query.order_by(Order.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Token", "Student", "Slot", "Status", "Subtotal", "Discount", "Tax", "Total", "Created At"])
    for o in orders:
        writer.writerow([
            o.token_number,
            o.user.name,
            o.slot.label,
            o.status,
            f"{o.subtotal:.2f}",
            f"{o.discount_amount:.2f}",
            f"{o.tax_amount:.2f}",
            f"{o.total_amount:.2f}",
            o.created_at.strftime("%Y-%m-%d %H:%M"),
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=canteen_sales_report.csv"},
    )


@reports_bp.route("/audit-logs")
@role_required("admin")
def audit_logs():
    """Display recent admin and staff actions."""
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(100).all()
    return render_template("reports/audit_logs.html", logs=logs)
