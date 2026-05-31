"""
Authentication routes — register, login, verify OTP, profile, logout.
All endpoints include proper error handling and input validation.
"""

import os
import logging
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, render_template, make_response, g

from app.models.user_model import (
    create_user,
    find_by_username,
    verify_password,
    update_last_login,
)
from app.services.otp_service import generate_and_store_otp, validate_otp, get_otp_status
from app.services.auth_service import create_jwt, jwt_required
from app.utils.mailer import send_otp_email
from app.utils.security import (
    sanitize_input,
    validate_email,
    validate_password_strength,
    validate_username,
    validate_otp_format,
)

logger = logging.getLogger(__name__)
auth_bp = Blueprint("auth", __name__)

# Store last OTP for development debugging
_last_generated_otp = {}


# ─────────────────────────────────────────────
# Page Routes (render templates)
# ─────────────────────────────────────────────

@auth_bp.route("/")
def index():
    """Redirect to login page."""
    return render_template("login.html")


@auth_bp.route("/login")
def login_page():
    """Render the login page."""
    return render_template("login.html")


@auth_bp.route("/register")
def register_page():
    """Render the registration page."""
    return render_template("register.html")


@auth_bp.route("/verify")
def verify_page():
    """Render the OTP verification page."""
    return render_template("verify_otp.html")


@auth_bp.route("/dashboard")
def dashboard_page():
    """Render the dashboard page (auth checked client-side)."""
    return render_template("dashboard.html")


# ─────────────────────────────────────────────
# API Routes
# ─────────────────────────────────────────────

@auth_bp.route("/api/register", methods=["POST"])
def register():
    """
    POST /api/register
    Body: { username, email, password }
    Creates a new user account with bcrypt-hashed password in MongoDB.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    username = sanitize_input(data.get("username", ""))
    email = sanitize_input(data.get("email", ""))
    password = data.get("password", "")

    # Validate username
    valid, msg = validate_username(username)
    if not valid:
        return jsonify({"error": msg}), 400

    # Validate email
    if not validate_email(email):
        return jsonify({"error": "Invalid email address."}), 400

    # Validate password strength
    valid, msg = validate_password_strength(password)
    if not valid:
        return jsonify({"error": msg}), 400

    try:
        user = create_user(username, email, password)
        return jsonify({
            "message": "Account created successfully.",
            "user_id": str(user["_id"]),
        }), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 409
    except Exception as e:
        return jsonify({"error": "Registration failed. Please try again."}), 500


@auth_bp.route("/api/login", methods=["POST"])
def login():
    """
    POST /api/login
    Body: { username, password }
    Step 1 of 2FA: Verify credentials → generate and send OTP.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    username = sanitize_input(data.get("username", ""))
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400

    # Find user in MongoDB
    user = find_by_username(username)
    if not user:
        # Don't reveal whether username exists — use generic message
        return jsonify({"error": "Invalid credentials."}), 401

    # Verify password
    if not verify_password(password, user["password"]):
        return jsonify({"error": "Invalid credentials."}), 401

    # Generate OTP and store in Redis
    try:
        user_id = str(user["_id"])
        otp = generate_and_store_otp(user_id)

        # Send OTP via email (or console in dev mode)
        send_otp_email(user["email"], otp, user["username"])

        # Store OTP for development debugging
        _last_generated_otp[user_id] = {"otp": otp, "email": user["email"]}

        # Mask email for the response
        email = user["email"]
        masked = email[:3] + "***" + email[email.index("@"):]

        return jsonify({
            "message": "OTP sent to your registered email.",
            "user_id": user_id,
            "email": masked,
        }), 200

    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 429
    except Exception as e:
        return jsonify({"error": "Failed to generate OTP. Please try again."}), 500


@auth_bp.route("/api/verify-otp", methods=["POST"])
def verify_otp_route():
    """
    POST /api/verify-otp
    Body: { user_id, otp }
    Step 2 of 2FA: Validate OTP → issue JWT token.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    user_id = sanitize_input(data.get("user_id", ""))
    otp = sanitize_input(data.get("otp", ""))

    if not user_id or not otp:
        return jsonify({"error": "User ID and OTP are required."}), 400

    # Validate OTP format (must be exactly 6 digits)
    if not validate_otp_format(otp):
        return jsonify({"error": "OTP must be exactly 6 digits."}), 400

    try:
        validate_otp(user_id, otp)

        # OTP valid — update last login time
        update_last_login(user_id)

        # Find user to include in JWT
        from app.models.user_model import find_by_id
        user = find_by_id(user_id)
        if not user:
            return jsonify({"error": "User not found."}), 404

        # Create JWT token
        token = create_jwt(user_id, user["username"])

        # Set token as httpOnly cookie + return in body
        response = make_response(jsonify({
            "message": "Authentication successful.",
            "token": token,
            "username": user["username"],
        }))
        response.set_cookie(
            "token",
            token,
            httponly=True,
            samesite="Strict",
            max_age=900,  # 15 minutes
        )
        return response, 200

    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except ValueError as e:
        return jsonify({"error": str(e)}), 401
    except Exception as e:
        return jsonify({"error": "Verification failed. Please try again."}), 500


@auth_bp.route("/api/profile", methods=["GET"])
@jwt_required
def profile():
    """
    GET /api/profile
    Protected route — requires valid JWT.
    Returns the authenticated user's profile data.
    """
    return jsonify({
        "user": g.current_user,
        "message": "Profile retrieved successfully.",
    }), 200


@auth_bp.route("/api/logout", methods=["POST"])
def logout():
    """
    POST /api/logout
    Clear the auth cookie.
    """
    response = make_response(jsonify({"message": "Logged out successfully."}))
    response.delete_cookie("token")
    return response, 200


# ─────────────────────────────────────────────
# DEBUG ENDPOINT (Development Only - REMOVE IN PRODUCTION)
# ─────────────────────────────────────────────

@auth_bp.route("/api/debug/get-otp", methods=["POST", "GET"])
def debug_get_otp():
    """
    DEBUG ENDPOINT — Get the last generated OTP for testing.
    ⚠️  SECURITY WARNING: Only available in DEVELOPMENT mode with FLASK_DEBUG=True
    ⚠️  MUST be removed or disabled in production!
    
    This endpoint is useful for automated testing and development only.
    In production: Set FLASK_DEBUG=False and this endpoint should return 403.
    
    Usage:
      GET  /api/debug/get-otp
      POST /api/debug/get-otp with { "user_id": "..." }
    """
    # ⚠️ PRODUCTION SECURITY CHECK: Disable this endpoint in production
    if os.getenv("FLASK_ENV") == "production":
        logger.warning("DEBUG /api/debug/get-otp attempted in production mode - BLOCKED")
        return jsonify({"error": "This endpoint is disabled in production"}), 403

    if not os.getenv("FLASK_DEBUG", "False").lower() == "true":
        logger.warning("DEBUG /api/debug/get-otp attempted without FLASK_DEBUG enabled")
        return jsonify({"error": "Debug mode not enabled"}), 403

    # Try to get user_id from request
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        user_id = data.get("user_id", "")
    else:
        user_id = request.args.get("user_id", "")

    # If user_id provided, return that specific OTP
    if user_id and user_id in _last_generated_otp:
        otp_data = _last_generated_otp[user_id]
        logger.info(f"DEBUG: OTP retrieved for user {user_id} (DEVELOPMENT ONLY)")
        return jsonify({
            "otp": otp_data["otp"],
            "email": otp_data["email"],
            "user_id": user_id,
            "warning": "⚠️ DEVELOPMENT ONLY: Remove this endpoint before deploying to production!"
        }), 200

    # Otherwise, return the most recent OTP
    if _last_generated_otp:
        # Get the most recently created OTP (last item)
        last_user_id = list(_last_generated_otp.keys())[-1]
        otp_data = _last_generated_otp[last_user_id]
        logger.info(f"DEBUG: Most recent OTP retrieved (DEVELOPMENT ONLY)")
        return jsonify({
            "otp": otp_data["otp"],
            "email": otp_data["email"],
            "user_id": last_user_id,
            "warning": "⚠️ DEVELOPMENT ONLY: Remove this endpoint before deploying to production!"
        }), 200

    return jsonify({"error": "No OTP found", "note": "Generate OTP using login first"}), 404
