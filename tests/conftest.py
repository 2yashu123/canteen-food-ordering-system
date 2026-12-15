"""Pytest fixtures for CampusBite Canteen Ordering System."""

import pytest
from app import create_app
from extensions import db
from models.user import User, Wallet
from models.menu import Category, MenuItem
from models.order import TimeSlot
from models.engagement import Coupon


@pytest.fixture
def app():
    """Create a fresh Flask app with an in-memory SQLite DB per test."""
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        _seed_minimal_data()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


def _seed_minimal_data():
    admin = User(name="Admin User", email="admin@test.edu", role="admin")
    admin.set_password("Admin@123")
    staff = User(name="Staff User", email="staff@test.edu", role="staff")
    staff.set_password("Staff@123")
    student = User(name="Student One", email="student@test.edu", role="student")
    student.set_password("Student@123")

    db.session.add_all([admin, staff, student])
    db.session.flush()

    db.session.add_all([
        Wallet(user_id=admin.id, balance=0.0),
        Wallet(user_id=staff.id, balance=0.0),
        Wallet(user_id=student.id, balance=500.0),
    ])

    cat = Category(name="Snacks", description="Quick bites", display_order=1)
    db.session.add(cat)
    db.session.flush()

    item1 = MenuItem(category_id=cat.id, name="Samosa", price=25.0, stock_qty=10, item_type="snack")
    item2 = MenuItem(category_id=cat.id, name="Masala Dosa", price=50.0, stock_qty=3, item_type="regular")
    db.session.add_all([item1, item2])

    slot1 = TimeSlot(label="12:00 PM - 12:30 PM", start_time="12:00", end_time="12:30", max_capacity=1)
    slot2 = TimeSlot(label="01:00 PM - 01:30 PM", start_time="13:00", end_time="13:30", max_capacity=10)
    db.session.add_all([slot1, slot2])

    coupon1 = Coupon(code="SAVE10", discount_type="percentage", discount_value=10.0, min_order_amount=50.0)
    coupon2 = Coupon(code="FLAT15", discount_type="flat", discount_value=15.0, min_order_amount=40.0)
    db.session.add_all([coupon1, coupon2])

    db.session.commit()


def login_as(client, email: str, password: str):
    """Helper to log in a user via POST /auth/login."""
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )
