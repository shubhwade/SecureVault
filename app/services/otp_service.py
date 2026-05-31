"""
OTP Service — The core of the 2FA system.

Handles OTP generation, secure storage in Redis, and validation.
OTPs are NEVER stored in plaintext — always bcrypt-hashed.

Redis Key Design:
  otp:{user_id}            → bcrypt hash of OTP   (TTL: 300s)
  otp_attempts:{user_id}   → failed attempt count  (TTL: 300s)
  otp_lock:{user_id}       → lockout flag "1"      (TTL: 900s)
  otp_cooldown:{user_id}   → resend cooldown "1"   (TTL: 60s)

Why Redis for OTP (not MongoDB):
  - Native TTL: OTPs auto-expire, no cleanup code needed
  - In-memory speed: Sub-millisecond reads for auth-critical paths
  - Atomic pipelines: No race conditions on multi-key operations
  - Single-threaded: All operations are inherently serialized
"""

import secrets
import bcrypt

from app.config.redis_client import redis_client
from app.config.settings import Config


# Key prefixes
_OTP_KEY = "otp:{}"
_ATTEMPTS_KEY = "otp_attempts:{}"
_LOCK_KEY = "otp_lock:{}"
_COOLDOWN_KEY = "otp_cooldown:{}"


def generate_and_store_otp(user_id: str) -> str:
    """
    Generate a cryptographically secure 6-digit OTP,
    hash it with bcrypt, and store in Redis with TTL.

    Returns the plaintext OTP (to be sent via email/SMS, never stored).

    Raises:
        PermissionError: If user is currently locked out.
        RuntimeError: If Redis is unavailable.
    """
    lock_key = _LOCK_KEY.format(user_id)
    otp_key = _OTP_KEY.format(user_id)
    attempts_key = _ATTEMPTS_KEY.format(user_id)
    cooldown_key = _COOLDOWN_KEY.format(user_id)

    # Check if user is locked out
    if redis_client.exists(lock_key):
        ttl = redis_client.ttl(lock_key)
        raise PermissionError(
            f"Account temporarily locked. Try again in {ttl // 60} min {ttl % 60} sec."
        )

    # Check resend cooldown
    if redis_client.exists(cooldown_key):
        ttl = redis_client.ttl(cooldown_key)
        raise RuntimeError(f"Please wait {ttl} seconds before requesting a new OTP.")

    # Generate 6-digit OTP using cryptographically secure random
    # secrets.randbelow uses os.urandom — suitable for banking-grade security
    otp = str(secrets.randbelow(900000) + 100000)  # Always 6 digits: 100000–999999

    # Hash the OTP with bcrypt before storing in Redis
    # Even if Redis is compromised, the attacker cannot recover the OTP
    hashed = bcrypt.hashpw(otp.encode("utf-8"), bcrypt.gensalt(rounds=10))

    # Atomic pipeline: store OTP hash + reset attempts + set cooldown
    pipe = redis_client.pipeline(transaction=True)
    pipe.setex(otp_key, Config.OTP_TTL, hashed.decode("utf-8"))
    pipe.setex(attempts_key, Config.OTP_TTL, "0")
    pipe.setex(cooldown_key, Config.OTP_COOLDOWN, "1")
    pipe.execute()

    return otp  # Send this via email/SMS — never log or store it


def validate_otp(user_id: str, submitted_otp: str) -> bool:
    """
    Validate a submitted OTP against the stored bcrypt hash.

    On success: Deletes OTP from Redis (one-time use) and returns True.
    On failure: Increments attempt counter.
    After 3 failures: Locks the user for 15 minutes.

    Raises:
        PermissionError: If account is locked.
        ValueError: If OTP is expired, not found, or invalid.
    """
    lock_key = _LOCK_KEY.format(user_id)
    otp_key = _OTP_KEY.format(user_id)
    attempts_key = _ATTEMPTS_KEY.format(user_id)

    # Check lockout
    if redis_client.exists(lock_key):
        ttl = redis_client.ttl(lock_key)
        raise PermissionError(
            f"Account locked due to too many failed attempts. "
            f"Try again in {ttl // 60} min {ttl % 60} sec."
        )

    # Fetch stored hash
    stored_hash = redis_client.get(otp_key)
    if not stored_hash:
        raise ValueError("OTP expired or not found. Please request a new one.")

    # Compare submitted OTP with stored bcrypt hash
    is_valid = bcrypt.checkpw(
        submitted_otp.encode("utf-8"),
        stored_hash.encode("utf-8"),
    )

    if is_valid:
        # SUCCESS — delete OTP immediately (one-time use, prevents replay attacks)
        pipe = redis_client.pipeline(transaction=True)
        pipe.delete(otp_key)
        pipe.delete(attempts_key)
        pipe.execute()
        return True

    # FAILURE — increment attempt counter
    attempts = redis_client.incr(attempts_key)

    if attempts >= Config.OTP_MAX_ATTEMPTS:
        # Lock the user: delete OTP data + set lock flag
        pipe = redis_client.pipeline(transaction=True)
        pipe.delete(otp_key)
        pipe.delete(attempts_key)
        pipe.setex(lock_key, Config.OTP_LOCKOUT_TTL, "1")
        pipe.execute()
        raise PermissionError(
            f"Too many failed attempts. Account locked for "
            f"{Config.OTP_LOCKOUT_TTL // 60} minutes."
        )

    remaining = Config.OTP_MAX_ATTEMPTS - attempts
    raise ValueError(f"Invalid OTP. {remaining} attempt(s) remaining.")


def get_otp_status(user_id: str) -> dict:
    """Get the current OTP status for a user (for frontend display)."""
    otp_key = _OTP_KEY.format(user_id)
    lock_key = _LOCK_KEY.format(user_id)
    attempts_key = _ATTEMPTS_KEY.format(user_id)

    is_locked = redis_client.exists(lock_key)
    has_otp = redis_client.exists(otp_key)
    otp_ttl = redis_client.ttl(otp_key) if has_otp else 0
    lock_ttl = redis_client.ttl(lock_key) if is_locked else 0
    attempts = int(redis_client.get(attempts_key) or 0)

    return {
        "has_active_otp": bool(has_otp),
        "otp_expires_in": max(otp_ttl, 0),
        "is_locked": bool(is_locked),
        "lock_expires_in": max(lock_ttl, 0),
        "failed_attempts": attempts,
        "max_attempts": Config.OTP_MAX_ATTEMPTS,
    }
