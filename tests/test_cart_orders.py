"""Tests for cart, order placement, slot capacity, cancellation, status flow, and feedback."""

from tests.conftest import login_as
from models.order import Order


def test_cart_add_update_remove(client):
    login_as(client, "student@test.edu", "Student@123")
    client.post("/cart/add/1", data={"quantity": 2}, follow_redirects=True)
    resp = client.get("/cart")
    assert b"Samosa" in resp.data
    assert b"50.00" in resp.data

    client.post("/cart/update/1", data={"quantity": 3}, follow_redirects=True)
    resp2 = client.get("/cart")
    assert b"75.00" in resp2.data

    client.post("/cart/remove/1", follow_redirects=True)
    resp3 = client.get("/cart")
    assert b"Your cart is empty" in resp3.data


def test_order_placement_and_slot_capacity(client, app):
    login_as(client, "student@test.edu", "Student@123")
    client.post("/cart/add/1", data={"quantity": 2})  # Rs. 50
    # Slot 1 has max_capacity=1
    resp = client.post(
        "/checkout",
        data={"slot_id": 1, "payment_method": "counter"},
        follow_redirects=True,
    )
    assert b"placed successfully" in resp.data

    # Second order on full Slot 1 should be rejected
    client.post("/cart/add/1", data={"quantity": 1})
    resp2 = client.post(
        "/checkout",
        data={"slot_id": 1, "payment_method": "counter"},
        follow_redirects=True,
    )
    assert b"is full" in resp2.data


def test_order_cancellation_only_when_placed(client, app):
    login_as(client, "student@test.edu", "Student@123")
    client.post("/cart/add/2", data={"quantity": 1})
    client.post("/checkout", data={"slot_id": 2, "payment_method": "wallet"}, follow_redirects=True)

    with app.app_context():
        order = Order.query.first()
        order_id = order.id

    # Cancel while Placed -> succeeds and refunds wallet
    resp_cancel = client.post(f"/orders/{order_id}/cancel", follow_redirects=True)
    assert b"has been cancelled" in resp_cancel.data

    # Place another order and move it to Preparing via Staff
    client.post("/cart/add/2", data={"quantity": 1})
    client.post("/checkout", data={"slot_id": 2, "payment_method": "counter"}, follow_redirects=True)
    with app.app_context():
        order2 = Order.query.order_by(Order.id.desc()).first()
        order2_id = order2.id

    client.post("/auth/logout")
    login_as(client, "staff@test.edu", "Staff@123")
    client.post(f"/staff/orders/{order2_id}/status", data={"status": "Preparing"}, follow_redirects=True)

    # Student cannot cancel once Preparing
    client.post("/auth/logout")
    login_as(client, "student@test.edu", "Student@123")
    resp_fail = client.post(f"/orders/{order2_id}/cancel", follow_redirects=True)
    assert b"cannot be cancelled" in resp_fail.data


def test_staff_status_flow_and_feedback(client, app):
    login_as(client, "student@test.edu", "Student@123")
    client.post("/cart/add/1", data={"quantity": 2})
    client.post("/checkout", data={"slot_id": 2, "payment_method": "counter"}, follow_redirects=True)

    with app.app_context():
        order_id = Order.query.first().id

    client.post("/auth/logout")
    login_as(client, "staff@test.edu", "Staff@123")
    for status in ("Preparing", "Ready", "Collected"):
        r = client.post(f"/staff/orders/{order_id}/status", data={"status": status}, follow_redirects=True)
        assert status.encode() in r.data

    # Student submits feedback on Collected order
    client.post("/auth/logout")
    login_as(client, "student@test.edu", "Student@123")
    fb = client.post(
        f"/orders/{order_id}/feedback",
        data={"rating": 5, "comment": "Great food!"},
        follow_redirects=True,
    )
    assert b"Thank you for your feedback" in fb.data
