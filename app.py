"""Application entry point and Flask application factory."""

import logging
import os
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, session
from flask_login import current_user

from config import config_by_name
from extensions import db, csrf, login_manager
from models.engagement import Notification


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    env_name = config_name or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(env_name, config_by_name["development"]))

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    # Register blueprints
    from blueprints.auth import auth_bp
    from blueprints.menu import menu_bp
    from blueprints.cart_orders import cart_orders_bp
    from blueprints.billing import billing_bp
    from blueprints.admin import admin_bp
    from blueprints.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(menu_bp)
    app.register_blueprint(cart_orders_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)

    # Inject cart count and unread notifications into all templates
    @app.context_processor
    def inject_globals():
        cart = session.get("cart", {})
        cart_count = sum(cart.values()) if isinstance(cart, dict) else 0
        unread_notifications = []
        if current_user.is_authenticated:
            unread_notifications = (
                Notification.query.filter_by(user_id=current_user.id, is_read=False)
                .order_by(Notification.created_at.desc())
                .limit(5)
                .all()
            )
        return {
            "cart_count": cart_count,
            "unread_notifications": unread_notifications,
        }

    # Friendly error handlers (Tier 3)
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.exception("Unhandled 500 error: %s", error)
        return render_template("errors/500.html"), 500

    # Configure structured logging
    if not app.testing:
        handler = RotatingFileHandler("canteen.log", maxBytes=512_000, backupCount=3)
        handler.setFormatter(
            logging.Formatter("[%(asctime)s] %(levelname)s in %(module)s: %(message)s")
        )
        handler.setLevel(logging.INFO)
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)

    # Ensure tables exist on startup
    with app.app_context():
        import models  # noqa: F401
        db.create_all()

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=True, host="127.0.0.1", port=5000)
