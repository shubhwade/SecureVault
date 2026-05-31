"""
Security utilities — input validation and sanitization.
"""

import re
import html


def sanitize_input(value: str) -> str:
    """Strip whitespace and escape HTML entities to prevent XSS."""
    if not isinstance(value, str):
        return ""
    return html.escape(value.strip())


def validate_email(email: str) -> bool:
    """Basic email format validation."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate password meets banking-grade requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    Returns (is_valid, message).
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character."
    return True, "Password meets requirements."


def validate_username(username: str) -> tuple[bool, str]:
    """
    Validate username:
    - 3–30 characters
    - Alphanumeric and underscores only
    """
    username = username.strip()
    if len(username) < 3 or len(username) > 30:
        return False, "Username must be 3–30 characters."
    if not re.match(r"^[a-zA-Z0-9_]+$", username):
        return False, "Username can only contain letters, numbers, and underscores."
    return True, "Valid username."


def validate_otp_format(otp: str) -> bool:
    """Validate OTP is exactly 6 digits."""
    return bool(re.match(r"^\d{6}$", otp.strip()))
