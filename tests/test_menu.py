"""Tests for menu browsing, search, filtering, and favourites."""

from tests.conftest import login_as


def test_menu_search_and_filter(client):
    resp = client.get("/menu?q=Samosa")
    assert resp.status_code == 200
    assert b"Samosa" in resp.data
    assert b"Masala Dosa" not in resp.data


def test_toggle_favourite(client):
    login_as(client, "student@test.edu", "Student@123")
    resp = client.post("/menu/favourite/1", follow_redirects=True)
    assert b"Added" in resp.data

    fav_page = client.get("/menu/favourites")
    assert b"Samosa" in fav_page.data

    resp2 = client.post("/menu/favourite/1", follow_redirects=True)
    assert b"Removed" in resp2.data


def test_menu_dashboard_and_emojis(client):
    from models.menu import MenuItem

    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Explore Menu" in resp.data
    assert b"Popular" in resp.data

    assert MenuItem(name="Idli Sambar (3 pcs)", price=35).emoji == "🍚"
    assert MenuItem(name="Veg Fried Rice & Manchurian", price=85).emoji == "🥡"
    assert MenuItem(name="Paneer Kathi Roll", price=65).emoji == "🌯"
    assert MenuItem(name="Mango Lassi", price=45).emoji == "🥭"
    assert MenuItem(name="Chocolate Brownie", price=50).emoji == "🍫"
