"""
OTP routes — resend OTP with cooldown and status check.
"""

from flask import Blueprint, request, jsonify

from app.models.user_model import find_by_id
from app.services.otp_service import generate_and_store_otp, get_otp_status
from app.utils.mailer import send_otp_email
from app.utils.security import sanitize_input

otp_bp = Blueprint("otp", __name__)


@otp_bp.route("/api/resend-otp", methods=["POST"])
def resend_otp():
    """
    POST /api/resend-otp
    Body: { user_id }
    Resend a new OTP (subject to cooldown and lockout).
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    user_id = sanitize_input(data.get("user_id", ""))
    if not user_id:
        return jsonify({"error": "User ID is required."}), 400

    # Verify user exists
    user = find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404

    try:
        otp = generate_and_store_otp(user_id)
        send_otp_email(user["email"], otp, user["username"])

        return jsonify({
            "message": "A new OTP has been sent to your email.",
        }), 200

    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 429
    except Exception as e:
        return jsonify({"error": "Failed to resend OTP."}), 500


@otp_bp.route("/api/otp-status", methods=["POST"])
def otp_status():
    """
    POST /api/otp-status
    Body: { user_id }
    Get the current OTP status (TTL, attempts, lock status).
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    user_id = sanitize_input(data.get("user_id", ""))
    if not user_id:
        return jsonify({"error": "User ID is required."}), 400

    status = get_otp_status(user_id)
    return jsonify(status), 200
