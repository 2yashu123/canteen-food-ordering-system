"""Category, MenuItem, and Favourite models."""

from extensions import db
from models.user import utcnow


class Category(db.Model):
    """Menu category (e.g., Breakfast, Lunch, Beverages, Snacks)."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), unique=True, nullable=False)
    description = db.Column(db.String(200), default="")
    display_order = db.Column(db.Integer, default=0, nullable=False)

    items = db.relationship("MenuItem", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Category {self.name}>"


class MenuItem(db.Model):
    """Food or beverage item available in the college canteen."""

    __tablename__ = "menu_items"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.String(300), default="")
    price = db.Column(db.Float, nullable=False)
    image_filename = db.Column(db.String(200), default="default-dish.jpg", nullable=False)
    item_type = db.Column(db.String(30), default="regular", nullable=False)  # Factory pattern type
    stock_qty = db.Column(db.Integer, default=20, nullable=False)
    is_available = db.Column(db.Boolean, default=True, nullable=False)
    is_sold_out = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    category = db.relationship("Category", back_populates="items")
    order_items = db.relationship("OrderItem", back_populates="menu_item", lazy="dynamic")
    favourited_by = db.relationship(
        "Favourite", back_populates="menu_item", lazy="dynamic", cascade="all, delete-orphan"
    )

    @property
    def is_orderable(self) -> bool:
        """True only when item is active, not sold out, and has stock."""
        return self.is_available and not self.is_sold_out and self.stock_qty > 0

    @property
    def emoji(self) -> str:
        """Return a dish-appropriate emoji for graceful image fallback."""
        n = (self.name or "").lower()
        if "dosa" in n:
            return "🥞"
        if "idli" in n:
            return "🍚"
        if "paratha" in n or "chole" in n or "bhature" in n:
            return "🫓"
        if "poha" in n:
            return "🥣"
        if "thali" in n:
            return "🍱"
        if "fried rice" in n or "manchurian" in n:
            return "🥡"
        if "paneer" in n and "roll" not in n:
            return "🧀"
        if "rajma" in n or "rice" in n:
            return "🍛"
        if "pav" in n or "bhaji" in n:
            return "🍲"
        if "roll" in n or "wrap" in n:
            return "🌯"
        if "maggi" in n or "noodle" in n:
            return "🍜"
        if "samosa" in n:
            return "🥟"
        if "sandwich" in n:
            return "🥪"
        if "chai" in n or "tea" in n:
            return "☕"
        if "coffee" in n:
            return "🧋"
        if "lassi" in n or "mango" in n:
            return "🥭"
        if "lime" in n or "soda" in n:
            return "🍋"
        if "gulab" in n or "jamun" in n:
            return "🍮"
        if "brownie" in n or "chocolate" in n or "cake" in n:
            return "🍫"
        return {"beverage": "🥤", "snack": "🥟", "combo": "🍱"}.get(self.item_type, "🍽️")

    def __repr__(self) -> str:
        return f"<MenuItem {self.name} (Rs.{self.price:.2f})>"


class Favourite(db.Model):
    """Join table for students' favourite menu items."""

    __tablename__ = "favourites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("user_id", "menu_item_id", name="uq_user_favourite_item"),
    )

    user = db.relationship("User", back_populates="favourites")
    menu_item = db.relationship("MenuItem", back_populates="favourited_by")
