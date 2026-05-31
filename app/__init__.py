"""
Flask Application Factory.
Initializes the app with all extensions, blueprints, and security middleware.
"""

import logging
from flask import Flask
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from app.config.settings import Config
from app.config.mongo_client import init_indexes
from app.utils.mailer import init_mail


def create_app():
    """Create and configure the Flask application."""

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    # Load configuration
    app.config["SECRET_KEY"] = Config.SECRET_KEY

    # ─── Logging ────────────────────────────────
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # ─── CORS ───────────────────────────────────
    CORS(app, supports_credentials=True)

    # ─── Rate Limiting ──────────────────────────
    # For development, always use in-memory storage to avoid Redis connection issues
    # In production, use Redis
    import os
    if os.getenv("FLASK_ENV") == "production":
        from app.config.redis_client import check_redis_health
        if check_redis_health():
            storage_uri = Config.REDIS_URL
            logging.info("Rate limiter: using Redis storage.")
        else:
            storage_uri = "memory://"
            logging.warning("Rate limiter: Redis unavailable, using in-memory storage.")
    else:
        storage_uri = "memory://"
        logging.info("Rate limiter: using in-memory storage (development mode).")

    Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["200 per hour"],
        storage_uri=storage_uri,
    )

    # ─── Flask-Mail ─────────────────────────────
    init_mail(app)

    # ─── Security Headers ──────────────────────
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        return response

    # ─── Register Blueprints ────────────────────
    from app.routes.auth_routes import auth_bp
    from app.routes.otp_routes import otp_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(otp_bp)

    # ─── Initialize MongoDB Indexes ─────────────
    with app.app_context():
        try:
            init_indexes()
            logging.info("MongoDB indexes created.")
        except Exception as e:
            logging.warning(f"MongoDB index creation: {e}")

    # ─── Health Check ───────────────────────────
    @app.route("/health")
    def health():
        from app.config.redis_client import check_redis_health
        from app.config.mongo_client import check_mongo_health

        redis_ok = check_redis_health()
        mongo_ok = check_mongo_health()

        status = "healthy" if (redis_ok and mongo_ok) else "degraded"
        return {
            "status": status,
            "redis": "connected" if redis_ok else "disconnected",
            "mongodb": "connected" if mongo_ok else "disconnected",
        }, 200 if status == "healthy" else 503

    return app
