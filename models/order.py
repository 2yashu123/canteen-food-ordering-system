"""TimeSlot, Order, OrderItem, and Payment models."""

from extensions import db
from models.user import utcnow


class TimeSlot(db.Model):
    """Pre-order pickup time slot with limited order capacity."""

    __tablename__ = "time_slots"

    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(60), unique=True, nullable=False)  # e.g., "12:00 PM - 12:30 PM"
    start_time = db.Column(db.String(10), nullable=False)  # "12:00"
    end_time = db.Column(db.String(10), nullable=False)    # "12:30"
    max_capacity = db.Column(db.Integer, default=15, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    orders = db.relationship("Order", back_populates="slot", lazy="dynamic")

    def active_order_count(self) -> int:
        """Count non-cancelled orders currently assigned to this slot."""
        return self.orders.filter(Order.status != "Cancelled").count()

    def remaining_capacity(self) -> int:
        """Return how many more orders can book this slot."""
        return max(0, self.max_capacity - self.active_order_count())

    @property
    def is_full(self) -> bool:
        return self.remaining_capacity() <= 0

    def __repr__(self) -> str:
        return f"<TimeSlot {self.label} ({self.remaining_capacity()}/{self.max_capacity} left)>"


class Order(db.Model):
    """Customer food order with status lifecycle and token number."""

    __tablename__ = "orders"

    VALID_STATUSES = ("Placed", "Preparing", "Ready", "Collected", "Cancelled")
    STATUS_TRANSITIONS = {
        "Placed": ("Preparing", "Cancelled"),
        "Preparing": ("Ready",),
        "Ready": ("Collected",),
        "Collected": (),
        "Cancelled": (),
    }

    id = db.Column(db.Integer, primary_key=True)
    token_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("time_slots.id"), nullable=False, index=True)
    coupon_id = db.Column(db.Integer, db.ForeignKey("coupons.id"), nullable=True)

    status = db.Column(db.String(20), default="Placed", nullable=False, index=True)
    subtotal = db.Column(db.Float, nullable=False)
    discount_amount = db.Column(db.Float, default=0.0, nullable=False)
    tax_amount = db.Column(db.Float, default=0.0, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    notes = db.Column(db.String(250), default="")

    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="orders")
    slot = db.relationship("TimeSlot", back_populates="orders")
    coupon = db.relationship("Coupon", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    payment = db.relationship("Payment", back_populates="order", uselist=False, cascade="all, delete-orphan")
    feedback = db.relationship("Feedback", back_populates="order", uselist=False, cascade="all, delete-orphan")

    def can_transition_to(self, new_status: str) -> bool:
        """Check if status transition is valid per state machine."""
        return new_status in self.STATUS_TRANSITIONS.get(self.status, ())

    @property
    def can_cancel(self) -> bool:
        """Students can cancel only while order status is 'Placed'."""
        return self.status == "Placed"

    def __repr__(self) -> str:
        return f"<Order {self.token_number} [{self.status}]>"


class OrderItem(db.Model):
    """Line item inside an Order (stores unit_price snapshot at order time for 3NF)."""

    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    line_total = db.Column(db.Float, nullable=False)

    order = db.relationship("Order", back_populates="items")
    menu_item = db.relationship("MenuItem", back_populates="order_items")

    def __repr__(self) -> str:
        return f"<OrderItem order={self.order_id} item={self.menu_item_id} x{self.quantity}>"


class Payment(db.Model):
    """Payment record linked 1-to-1 with an Order."""

    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), unique=True, nullable=False)
    method = db.Column(db.String(20), nullable=False)  # 'counter' or 'wallet'
    status = db.Column(db.String(20), default="Pending", nullable=False)  # Pending, Paid, Refunded
    amount = db.Column(db.Float, nullable=False)
    paid_at = db.Column(db.DateTime, nullable=True)

    order = db.relationship("Order", back_populates="payment")

    def __repr__(self) -> str:
        return f"<Payment order={self.order_id} {self.method} [{self.status}]>"
