"""
Auth Service — JWT token management.
Handles token creation, verification, and the jwt_required decorator.
"""

import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import request, jsonify, g

from app.config.settings import Config
from app.models.user_model import find_by_id


def create_jwt(user_id: str, username: str) -> str:
    """
    Create a signed JWT token with user identity and expiry.
    Uses HS256 algorithm with a secret key from environment.
    """
    payload = {
        "user_id": str(user_id),
        "username": username,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=Config.JWT_EXPIRY_MINUTES),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def decode_jwt(token: str) -> dict:
    """
    Decode and verify a JWT token.
    Raises jwt.ExpiredSignatureError if expired.
    Raises jwt.InvalidTokenError if tampered or invalid.
    """
    return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])


def jwt_required(f):
    """
    Decorator to protect routes.
    Extracts JWT from Authorization header (Bearer <token>)
    or from the 'token' cookie.
    Sets g.current_user with the decoded user data.
    """

    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        # Check Authorization header first
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]

        # Fallback to cookie
        if not token:
            token = request.cookies.get("token")

        if not token:
            return jsonify({"error": "Authentication required."}), 401

        try:
            payload = decode_jwt(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired. Please login again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token."}), 401

        # Verify user still exists in database
        user = find_by_id(payload.get("user_id"))
        if not user:
            return jsonify({"error": "User not found."}), 401

        g.current_user = {
            "user_id": str(user["_id"]),
            "username": user["username"],
            "email": user["email"],
        }

        return f(*args, **kwargs)

    return decorated
