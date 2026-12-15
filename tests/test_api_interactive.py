"""Tests for the interactive JSON API endpoints (menu, cart, coupon, wallet, tracking, staff, reports)."""

from tests.conftest import login_as
from models.order import Order


def test_api_menu_search_sort_and_favourite(client):
    resp = client.get("/api/menu?q=Samosa&available=1&sort=price_asc")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "Samosa"

    login_as(client, "student@test.edu", "Student@123")
    fav_resp = client.post("/api/menu/favourite/1")
    assert fav_resp.status_code == 200
    assert fav_resp.get_json()["favourited"] is True


def test_api_cart_coupon_and_wallet(client):
    login_as(client, "student@test.edu", "Student@123")

    add_resp = client.post("/api/cart/add/1", json={"quantity": 2})
    assert add_resp.status_code == 200
    assert add_resp.get_json()["count"] == 2

    upd_resp = client.post("/api/cart/update/1", json={"quantity": 3})
    assert upd_resp.status_code == 200
    assert upd_resp.get_json()["subtotal"] == 75.0

    # Valid coupon
    c_ok = client.post("/api/coupon/validate", json={"code": "SAVE10"})
    assert c_ok.status_code == 200
    assert c_ok.get_json()["valid"] is True
    assert c_ok.get_json()["discount"] == 7.5

    # Invalid coupon
    c_bad = client.post("/api/coupon/validate", json={"code": "NOPE"})
    assert c_bad.status_code == 404

    # Wallet top-up
    w_resp = client.post("/billing/api/wallet/topup", json={"amount": 100})
    assert w_resp.status_code == 200
    assert w_resp.get_json()["balance"] == 600.0

    # Remove from cart
    rm_resp = client.post("/api/cart/remove/1")
    assert rm_resp.status_code == 200
    assert rm_resp.get_json()["count"] == 0


def test_api_order_polling_and_staff_kanban(client, app):
    login_as(client, "student@test.edu", "Student@123")
    client.post("/api/cart/add/1", json={"quantity": 2})
    client.post("/checkout", data={"slot_id": 2, "payment_method": "counter"})

    with app.app_context():
        order_id = Order.query.first().id

    poll = client.get(f"/api/orders/{order_id}/status")
    assert poll.status_code == 200
    assert poll.get_json()["status"] == "Placed"

    client.post("/auth/logout")
    login_as(client, "staff@test.edu", "Staff@123")
    kanban = client.get("/api/staff/orders")
    assert kanban.status_code == 200
    assert len(kanban.get_json()["orders"]) == 1

    move = client.post(f"/api/staff/orders/{order_id}/status", json={"status": "Preparing"})
    assert move.status_code == 200
    assert move.get_json()["status"] == "Preparing"

    sold = client.post("/api/staff/menu/1/toggle-sold-out")
    assert sold.status_code == 200
    assert sold.get_json()["is_sold_out"] is True


def test_api_reports_date_filter(client):
    login_as(client, "admin@test.edu", "Admin@123")
    rep = client.get("/reports/api/data?days=7")
    assert rep.status_code == 200
    data = rep.get_json()
    assert "total_revenue" in data
    assert "daily_labels" in data
