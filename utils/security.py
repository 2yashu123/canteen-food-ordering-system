"""Input sanitisation, login rate limiting, and audit logging helpers."""

import re
from datetime import timedelta
from flask import current_app
from markupsafe import escape
from extensions import db
from models.user import utcnow
from models.engagement import AuditLog

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def sanitize_text(value: str | None, max_len: int = 300) -> str:
    """Trim whitespace, strip control characters, and limit length.

    Jinja2 auto-escapes HTML on render; this additionally prevents raw angle
    brackets or oversized payloads from entering the database.
    """
    if not value:
        return ""
    cleaned = re.sub(r"[\x00-\x1f\x7f]", "", str(value).strip())
    cleaned = str(escape(cleaned))
    return cleaned[:max_len]


def is_valid_email(email: str) -> bool:
    """Return True if email matches standard format."""
    return bool(email and EMAIL_REGEX.match(email.strip()))


def is_valid_password(password: str) -> tuple[bool, str]:
    """Validate password strength (at least 6 chars with a letter and digit)."""
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "Password must include at least one letter and one number."
    return True, ""


def record_failed_login(user) -> None:
    """Increment failed login counter and lock account if threshold exceeded."""
    max_attempts = current_app.config.get("MAX_LOGIN_ATTEMPTS", 5)
    lockout_minutes = current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15)

    user.failed_login_attempts += 1
    if user.failed_login_attempts >= max_attempts:
        user.locked_until = utcnow() + timedelta(minutes=lockout_minutes)
    db.session.commit()


def reset_login_attempts(user) -> None:
    """Reset failed login counter after a successful login."""
    if user.failed_login_attempts > 0 or user.locked_until is not None:
        user.failed_login_attempts = 0
        user.locked_until = None
        db.session.commit()


def log_audit(actor_id: int, action: str, target_type: str, target_id: int | None = None, details: str = "") -> None:
    """Record an administrative or staff action in the AuditLog table."""
    entry = AuditLog(
        actor_id=actor_id,
        action=action[:80],
        target_type=target_type[:40],
        target_id=target_id,
        details=sanitize_text(details, 300),
    )
    db.session.add(entry)
    db.session.commit()
