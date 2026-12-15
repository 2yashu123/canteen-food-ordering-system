"""Tests for Admin CRUD, low-stock alerts, CSV reports, audit logs, and error pages."""

import io
import os
from tests.conftest import login_as
from models.menu import MenuItem


def test_admin_dashboard_and_crud(client):
    login_as(client, "admin@test.edu", "Admin@123")

    dash = client.get("/admin/")
    assert dash.status_code == 200
    assert b"Low-Stock Alerts" in dash.data
    assert b"Order Status Mix" in dash.data
    assert b"Masala Dosa" in dash.data  # stock_qty=3 <= 5

    # Create category and menu item via Factory
    client.post("/admin/categories", data={"name": "Desserts", "display_order": 5}, follow_redirects=True)
    resp = client.post(
        "/admin/menu-items",
        data={
            "name": "Gulab Jamun",
            "category_id": 1,
            "price": 30.0,
            "stock_qty": 20,
            "item_type": "snack",
        },
        follow_redirects=True,
    )
    assert b"Gulab Jamun" in resp.data

    # Reports & CSV export
    rep = client.get("/reports/")
    assert rep.status_code == 200
    csv_resp = client.get("/reports/export-csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.mimetype

    # Audit logs recorded
    logs = client.get("/reports/audit-logs")
    assert b"CREATE_MENU_ITEM" in logs.data


def test_404_page(client):
    resp = client.get("/nonexistent-page-xyz")
    assert resp.status_code == 404
    assert b"404" in resp.data


def test_admin_image_upload_validation(client, app):
    login_as(client, "admin@test.edu", "Admin@123")

    # Reject invalid extension
    bad_ext = client.post(
        "/admin/menu-items",
        data={
            "name": "Bad File Dish",
            "category_id": 1,
            "price": 20.0,
            "image_file": (io.BytesIO(b"hello"), "notes.txt"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Only JPG, PNG, and WEBP images are allowed" in bad_ext.data

    # Reject > 2 MB image
    big_file = client.post(
        "/admin/menu-items",
        data={
            "name": "Huge Image Dish",
            "category_id": 1,
            "price": 20.0,
            "image_file": (io.BytesIO(b"x" * (2 * 1024 * 1024 + 10)), "huge.jpg"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Image size must be under 2 MB" in big_file.data

    # Accept valid PNG upload
    ok_resp = client.post(
        "/admin/menu-items",
        data={
            "name": "Paneer Wrap",
            "category_id": 1,
            "price": 60.0,
            "image_file": (io.BytesIO(b"\x89PNG\r\n\x1a\nfakeimg"), "wrap.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Paneer Wrap" in ok_resp.data

    with app.app_context():
        item = MenuItem.query.filter_by(name="Paneer Wrap").first()
        assert item is not None
        assert item.image_filename.endswith("_wrap.png")
        saved_path = os.path.join(app.root_path, "static", "img", item.image_filename)
        assert os.path.exists(saved_path)
        os.remove(saved_path)
