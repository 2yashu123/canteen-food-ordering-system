"""Tests for authentication, password reset, login lockout, and role-based access."""

from tests.conftest import login_as


def test_register_and_login_student(client):
    resp = client.post(
        "/auth/register",
        data={
            "name": "New Student",
            "email": "new@test.edu",
            "password": "Pass1234",
            "confirm_password": "Pass1234",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Registration successful" in resp.data

    resp_login = login_as(client, "new@test.edu", "Pass1234")
    assert b"Welcome back, New Student" in resp_login.data


def test_login_lockout_after_max_attempts(client):
    for _ in range(5):
        resp = client.post(
            "/auth/login",
            data={"email": "student@test.edu", "password": "WrongPassword1"},
            follow_redirects=True,
        )
    assert b"temporarily locked" in resp.data

    # Even with correct password, locked user is blocked
    resp2 = login_as(client, "student@test.edu", "Student@123")
    assert b"Too many failed login attempts" in resp2.data


def test_role_access_control(client):
    # Unauthenticated user redirected to login
    assert client.get("/admin/").status_code == 302

    # Student cannot access staff or admin routes (403)
    login_as(client, "student@test.edu", "Student@123")
    assert client.get("/admin/").status_code == 403
    assert client.get("/staff/dashboard").status_code == 403
    assert client.get("/reports/").status_code == 403

    # Staff can access staff dashboard but not admin
    client.post("/auth/logout")
    login_as(client, "staff@test.edu", "Staff@123")
    assert client.get("/staff/dashboard").status_code == 200
    assert client.get("/admin/").status_code == 403


def test_forgot_and_reset_password(client, app):
    from models.user import User

    resp = client.post("/auth/forgot-password", data={"email": "student@test.edu"})
    assert resp.status_code == 200

    with app.app_context():
        user = User.query.filter_by(email="student@test.edu").first()
        token = user.reset_token
        assert token is not None

    resp_reset = client.post(
        f"/auth/reset-password/{token}",
        data={"password": "NewPass123", "confirm_password": "NewPass123"},
        follow_redirects=True,
    )
    assert b"Password has been reset" in resp_reset.data
    resp_login = login_as(client, "student@test.edu", "NewPass123")
    assert b"Welcome back" in resp_login.data
