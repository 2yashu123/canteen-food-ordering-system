"""Role-based access control decorators."""

from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def role_required(*roles: str):
    """Restrict a route to authenticated users whose role is in `roles`.

    Usage:
        @role_required("admin")
        @role_required("staff", "admin")
    """

    def decorator(func):
        @wraps(func)
        @login_required
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or not current_user.has_role(*roles):
                abort(403)
            return func(*args, **kwargs)

        return wrapper

    return decorator
