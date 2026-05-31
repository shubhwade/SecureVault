"""
User model — MongoDB operations for user accounts.
Passwords are always stored as bcrypt hashes.
"""

from datetime import datetime, timezone
from bson import ObjectId
import bcrypt

from app.config.mongo_client import users_collection


def create_user(username: str, email: str, password: str) -> dict:
    """
    Register a new user.
    Hashes password with bcrypt (12 rounds) before storage.
    Raises ValueError if username or email already exists.
    """
    # Hash the password — never store plaintext
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12))

    user_doc = {
        "username": username.strip().lower(),
        "email": email.strip().lower(),
        "password": hashed,
        "created_at": datetime.now(timezone.utc),
        "last_login": None,
    }

    try:
        result = users_collection.insert_one(user_doc)
        user_doc["_id"] = result.inserted_id
        return user_doc
    except Exception as e:
        if "duplicate key" in str(e).lower():
            raise ValueError("Username or email already exists.")
        raise


def find_by_username(username: str) -> dict | None:
    """Find a user by username (case-insensitive)."""
    return users_collection.find_one({"username": username.strip().lower()})


def find_by_id(user_id: str) -> dict | None:
    """Find a user by their MongoDB ObjectId."""
    try:
        return users_collection.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return None


def update_last_login(user_id: str):
    """Update the last_login timestamp after successful authentication."""
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"last_login": datetime.now(timezone.utc)}},
    )


def verify_password(plain_password: str, hashed_password: bytes) -> bool:
    """Compare a plaintext password against its bcrypt hash."""
    if isinstance(hashed_password, str):
        hashed_password = hashed_password.encode("utf-8")
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password)
