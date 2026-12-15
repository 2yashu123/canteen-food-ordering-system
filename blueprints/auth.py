"""Authentication Blueprint: register, login, logout, password reset, profile."""

import secrets
from datetime import timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from models.user import User, Wallet, utcnow
from utils.security import (
    sanitize_text,
    is_valid_email,
    is_valid_password,
    record_failed_login,
    reset_login_attempts,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new student account and create an initial wallet."""
    if current_user.is_authenticated:
        return redirect(url_for("menu.index"))

    if request.method == "POST":
        name = sanitize_text(request.form.get("name"), 100)
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        if not name:
            flash("Full name is required.", "danger")
            return render_template("auth/register.html")

        if not is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/register.html")

        ok, msg = is_valid_password(password)
        if not ok:
            flash(msg, "danger")
            return render_template("auth/register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html")

        user = User(name=name, email=email, role="student")
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        wallet = Wallet(user_id=user.id, balance=0.0)
        db.session.add(wallet)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate user with login attempt rate limiting and role redirect."""
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = User.query.filter_by(email=email).first()
        if not user:
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        if not user.is_active_account:
            flash("Your account has been deactivated. Contact the canteen admin.", "danger")
            return render_template("auth/login.html")

        if user.is_locked():
            flash("Too many failed login attempts. Please try again later.", "danger")
            return render_template("auth/login.html")

        if not user.check_password(password):
            record_failed_login(user)
            remaining = max(0, current_app.config.get("MAX_LOGIN_ATTEMPTS", 5) - user.failed_login_attempts)
            if user.is_locked():
                flash("Account temporarily locked due to multiple failed attempts.", "danger")
            else:
                flash(f"Invalid email or password. {remaining} attempt(s) remaining.", "danger")
            return render_template("auth/login.html")

        reset_login_attempts(user)
        login_user(user)
        session.permanent = True  # Enforce PERMANENT_SESSION_LIFETIME timeout
        current_app.logger.info("User logged in: %s (%s)", user.email, user.role)
        flash(f"Welcome back, {user.name}!", "success")

        next_page = request.args.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)
        return _redirect_by_role(user)

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    """Log out current user and clear session cart."""
    session.pop("cart", None)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Simulated email password-reset token generator (Tier 2)."""
    simulated_reset_link = None
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expires = utcnow() + timedelta(minutes=30)
            db.session.commit()
            simulated_reset_link = url_for("auth.reset_password", token=token, _external=True)
            current_app.logger.info("Simulated reset link generated for %s", email)
        flash(
            "If an account exists for that email, a password reset link has been generated below (simulated email).",
            "info",
        )
    return render_template("auth/forgot_password.html", simulated_reset_link=simulated_reset_link)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    """Verify reset token and update user password."""
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.reset_token_expires or utcnow() > user.reset_token_expires:
        flash("Invalid or expired password reset link.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""
        ok, msg = is_valid_password(password)
        if not ok:
            flash(msg, "danger")
            return render_template("auth/reset_password.html", token=token)
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/reset_password.html", token=token)

        user.set_password(password)
        user.reset_token = None
        user.reset_token_expires = None
        user.failed_login_attempts = 0
        user.locked_until = None
        db.session.commit()
        flash("Password has been reset! You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", token=token)


@auth_bp.route("/profile")
@login_required
def profile():
    """View logged-in user's profile and wallet summary."""
    return render_template("auth/profile.html")


def _redirect_by_role(user: User):
    """Redirect user to their primary dashboard after login."""
    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if user.role == "staff":
        return redirect(url_for("cart_orders.staff_dashboard"))
    return redirect(url_for("menu.index"))
