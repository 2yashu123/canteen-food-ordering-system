"""Tests for Strategy pattern coupons, billing invoice, QR code, and wallet top-up."""

from tests.conftest import login_as
from models.order import Order
from patterns.strategy import (
    BillingCalculator,
    PercentageDiscountStrategy,
    FlatDiscountStrategy,
    StudentSpecialStrategy,
    StandardTaxStrategy,
)


def test_strategy_pattern_discount_and_tax():
    calc_pct = BillingCalculator(PercentageDiscountStrategy(10), StandardTaxStrategy(0.05))
    res = calc_pct.compute(100.0)
    assert res["discount"] == 10.0
    assert res["tax"] == 4.5  # 5% of 90
    assert res["total"] == 94.5

    calc_flat = BillingCalculator(FlatDiscountStrategy(20), StandardTaxStrategy(0.05))
    res2 = calc_flat.compute(100.0)
    assert res2["discount"] == 20.0
    assert res2["total"] == 84.0

    calc_student = BillingCalculator(StudentSpecialStrategy(10), StandardTaxStrategy(0.05))
    res3 = calc_student.compute(100.0)
    assert res3["discount"] == 15.0  # 10% + Rs. 5 bonus


def test_checkout_with_coupon_and_invoice_qr(client, app):
    login_as(client, "student@test.edu", "Student@123")
    client.post("/cart/add/1", data={"quantity": 2})  # Rs. 50
    resp = client.post(
        "/checkout",
        data={"slot_id": 2, "payment_method": "wallet", "coupon_code": "SAVE10"},
        follow_redirects=True,
    )
    assert b"placed successfully" in resp.data

    with app.app_context():
        order = Order.query.first()
        assert order.discount_amount == 5.0
        assert order.tax_amount == 2.25
        assert order.total_amount == 47.25
        order_id = order.id

    inv = client.get(f"/billing/invoice/{order_id}")
    assert inv.status_code == 200
    assert b"CampusBite Canteen Invoice" in inv.data

    qr = client.get(f"/billing/qr/{order_id}")
    assert qr.status_code == 200
    assert qr.mimetype == "image/png"


def test_wallet_topup(client):
    login_as(client, "student@test.edu", "Student@123")
    resp = client.post("/billing/wallet", data={"amount": 150}, follow_redirects=True)
    assert b"Rs. 650.00" in resp.data
