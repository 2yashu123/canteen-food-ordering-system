"""Menu Blueprint: browse, search, filter, item details, favourites, and JSON API."""

from sqlalchemy import func
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user

from extensions import db
from models.menu import Category, MenuItem, Favourite
from models.order import Order, OrderItem, TimeSlot
from models.engagement import Coupon, Feedback
from utils.security import sanitize_text

menu_bp = Blueprint("menu", __name__)


def _query_filtered_items(query: str, category_id: int | None, only_available: bool, sort_by: str):
    """Return filtered MenuItems along with popularity and average rating maps."""
    items_query = MenuItem.query

    if query:
        items_query = items_query.filter(
            db.or_(
                MenuItem.name.ilike(f"%{query}%"),
                MenuItem.description.ilike(f"%{query}%"),
            )
        )
    if category_id:
        items_query = items_query.filter_by(category_id=category_id)
    if only_available:
        items_query = items_query.filter(
            MenuItem.is_available.is_(True),
            MenuItem.is_sold_out.is_(False),
            MenuItem.stock_qty > 0,
        )

    items = items_query.order_by(MenuItem.category_id, MenuItem.name).all()

    # Popularity (total units ordered in non-cancelled orders)
    pop_rows = (
        db.session.query(OrderItem.menu_item_id, func.sum(OrderItem.quantity))
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.status != "Cancelled")
        .group_by(OrderItem.menu_item_id)
        .all()
    )
    pop_map = {item_id: int(qty or 0) for item_id, qty in pop_rows}

    # Average rating per menu item via orders -> feedback
    rating_rows = (
        db.session.query(OrderItem.menu_item_id, func.avg(Feedback.rating))
        .join(Order, Order.id == OrderItem.order_id)
        .join(Feedback, Feedback.order_id == Order.id)
        .group_by(OrderItem.menu_item_id)
        .all()
    )
    rating_map = {item_id: round(float(avg or 0.0), 1) for item_id, avg in rating_rows}

    if sort_by == "price_asc":
        items.sort(key=lambda x: x.price)
    elif sort_by == "price_desc":
        items.sort(key=lambda x: x.price, reverse=True)
    elif sort_by == "popular":
        items.sort(key=lambda x: pop_map.get(x.id, 0), reverse=True)
    elif sort_by == "rating":
        items.sort(key=lambda x: rating_map.get(x.id, 0.0), reverse=True)

    return items, pop_map, rating_map


@menu_bp.route("/")
@menu_bp.route("/menu")
def index():
    """Display canteen menu dashboard with interactive search, category chips, and Quick View."""
    query = sanitize_text(request.args.get("q"), 80)
    category_id = request.args.get("category_id", type=int)
    only_available = request.args.get("available", "0") == "1"
    sort_by = request.args.get("sort", "default")

    categories = Category.query.order_by(Category.display_order, Category.name).all()
    items, pop_map, rating_map = _query_filtered_items(query, category_id, only_available, sort_by)

    cat_count_rows = (
        db.session.query(MenuItem.category_id, func.count(MenuItem.id))
        .filter(MenuItem.is_available.is_(True))
        .group_by(MenuItem.category_id)
        .all()
    )
    category_counts = {cid: int(cnt) for cid, cnt in cat_count_rows}
    available_count = MenuItem.query.filter(
        MenuItem.is_available.is_(True),
        MenuItem.is_sold_out.is_(False),
        MenuItem.stock_qty > 0,
    ).count()
    total_menu_count = MenuItem.query.filter(MenuItem.is_available.is_(True)).count()
    open_slots_count = TimeSlot.query.filter_by(is_active=True).count()
    active_coupons = Coupon.query.filter_by(is_active=True).order_by(Coupon.min_order_amount).all()

    fav_ids = set()
    active_orders = []
    if current_user.is_authenticated:
        fav_ids = {f.menu_item_id for f in Favourite.query.filter_by(user_id=current_user.id).all()}
        active_orders = (
            Order.query.filter(
                Order.user_id == current_user.id,
                Order.status.in_(["Placed", "Preparing", "Ready"]),
            )
            .order_by(Order.created_at.desc())
            .all()
        )

    is_filtered = bool(query or category_id or only_available)
    featured_items = []
    if not is_filtered:
        orderable_items = [item for item in items if item.is_orderable]
        featured_items = sorted(
            orderable_items,
            key=lambda x: (pop_map.get(x.id, 0), rating_map.get(x.id, 0.0)),
            reverse=True,
        )[:4]

    return render_template(
        "menu/index.html",
        categories=categories,
        items=items,
        selected_category=category_id,
        query=query,
        only_available=only_available,
        sort_by=sort_by,
        fav_ids=fav_ids,
        pop_map=pop_map,
        rating_map=rating_map,
        category_counts=category_counts,
        available_count=available_count,
        total_menu_count=total_menu_count,
        open_slots_count=open_slots_count,
        active_coupons=active_coupons,
        active_orders=active_orders,
        featured_items=featured_items,
        is_filtered=is_filtered,
    )


@menu_bp.route("/api/menu")
def api_menu():
    """JSON endpoint for live search, category chips, in-stock toggle, and sorting."""
    query = sanitize_text(request.args.get("q"), 80)
    category_id = request.args.get("category_id", type=int)
    only_available = request.args.get("available", "0") == "1"
    sort_by = request.args.get("sort", "default")

    items, pop_map, rating_map = _query_filtered_items(query, category_id, only_available, sort_by)
    fav_ids = set()
    if current_user.is_authenticated:
        fav_ids = {f.menu_item_id for f in Favourite.query.filter_by(user_id=current_user.id).all()}

    return jsonify(
        {
            "items": [
                {
                    "id": item.id,
                    "name": item.name,
                    "description": item.description,
                    "price": item.price,
                    "image_filename": item.image_filename,
                    "image_url": url_for("static", filename=f"img/{item.image_filename}"),
                    "emoji": item.emoji,
                    "category": item.category.name,
                    "item_type": item.item_type,
                    "stock_qty": item.stock_qty,
                    "is_orderable": item.is_orderable,
                    "is_favourite": item.id in fav_ids,
                    "order_count": pop_map.get(item.id, 0),
                    "avg_rating": rating_map.get(item.id, 0.0),
                    "detail_url": url_for("menu.detail", item_id=item.id),
                }
                for item in items
            ]
        }
    )


@menu_bp.route("/menu/item/<int:item_id>")
def detail(item_id: int):
    """Show detailed view of a single menu item."""
    item = MenuItem.query.get_or_404(item_id)
    is_fav = False
    if current_user.is_authenticated:
        is_fav = (
            Favourite.query.filter_by(user_id=current_user.id, menu_item_id=item.id).first()
            is not None
        )
    return render_template("menu/detail.html", item=item, is_fav=is_fav)


@menu_bp.route("/menu/favourite/<int:item_id>", methods=["POST"])
@login_required
def toggle_favourite(item_id: int):
    """Toggle a menu item in the current user's favourites (form fallback)."""
    item = MenuItem.query.get_or_404(item_id)
    existing = Favourite.query.filter_by(user_id=current_user.id, menu_item_id=item.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash(f"Removed '{item.name}' from favourites.", "info")
    else:
        db.session.add(Favourite(user_id=current_user.id, menu_item_id=item.id))
        db.session.commit()
        flash(f"Added '{item.name}' to favourites.", "success")
    return redirect(request.referrer or url_for("menu.index"))


@menu_bp.route("/api/menu/favourite/<int:item_id>", methods=["POST"])
@login_required
def api_toggle_favourite(item_id: int):
    """AJAX endpoint to toggle favourite with pop animation."""
    item = MenuItem.query.get_or_404(item_id)
    existing = Favourite.query.filter_by(user_id=current_user.id, menu_item_id=item.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({"favourited": False, "message": f"Removed '{item.name}' from favourites."})
    db.session.add(Favourite(user_id=current_user.id, menu_item_id=item.id))
    db.session.commit()
    return jsonify({"favourited": True, "message": f"Added '{item.name}' to favourites."})


@menu_bp.route("/menu/favourites")
@login_required
def favourites():
    """List the current user's favourite menu items."""
    fav_rows = (
        Favourite.query.filter_by(user_id=current_user.id)
        .join(MenuItem)
        .order_by(MenuItem.name)
        .all()
    )
    items = [row.menu_item for row in fav_rows]
    return render_template("menu/favourites.html", items=items)
