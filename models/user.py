"""User and Wallet models."""

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager


def utcnow():
    """Return current UTC datetime (naive for SQLite compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Represents a Student, Canteen Staff, or Admin user."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # student, staff, admin
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)

    # Security: login attempt limiting & password reset
    failed_login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)
    reset_token = db.Column(db.String(128), nullable=True, index=True)
    reset_token_expires = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # Relationships
    wallet = db.relationship("Wallet", back_populates="user", uselist=False, cascade="all, delete-orphan")
    orders = db.relationship("Order", back_populates="user", lazy="dynamic")
    notifications = db.relationship(
        "Notification", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )
    favourites = db.relationship(
        "Favourite", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )

    def set_password(self, password: str) -> None:
        """Hash and store a plaintext password using Werkzeug PBKDF2/scrypt."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify plaintext password against stored hash."""
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self) -> bool:
        """Flask-Login active flag."""
        return self.is_active_account

    def is_locked(self) -> bool:
        """Return True if the account is temporarily locked due to failed logins."""
        if self.locked_until and utcnow() < self.locked_until:
            return True
        return False

    def has_role(self, *roles: str) -> bool:
        """Check whether the user holds one of the specified roles."""
        return self.role in roles

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


class Wallet(db.Model):
    """Student digital wallet for simulated pre-paid canteen balance."""

    __tablename__ = "wallets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    balance = db.Column(db.Float, default=0.0, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = db.relationship("User", back_populates="wallet")

    def credit(self, amount: float) -> None:
        """Add funds to wallet."""
        if amount <= 0:
            raise ValueError("Top-up amount must be positive.")
        self.balance = round(self.balance + amount, 2)

    def debit(self, amount: float) -> None:
        """Deduct funds from wallet if balance is sufficient."""
        if amount <= 0:
            raise ValueError("Debit amount must be positive.")
        if self.balance < amount:
            raise ValueError("Insufficient wallet balance.")
        self.balance = round(self.balance - amount, 2)

    def __repr__(self) -> str:
        return f"<Wallet user_id={self.user_id} balance={self.balance:.2f}>"


@login_manager.user_loader
def load_user(user_id: str):
    """Flask-Login callback to reload user object from session ID."""
    return db.session.get(User, int(user_id))
