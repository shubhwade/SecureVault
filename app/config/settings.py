"""
Configuration settings loaded from environment variables.
All sensitive values are read from .env — never hardcoded.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration."""

    # Flask
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "change-me")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me")
    JWT_EXPIRY_MINUTES = int(os.getenv("JWT_EXPIRY_MINUTES", "15"))

    # Redis
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # MongoDB
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "banking_2fa")

    # OTP
    OTP_TTL = int(os.getenv("OTP_TTL", "300"))                # 5 minutes
    OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "3"))
    OTP_LOCKOUT_TTL = int(os.getenv("OTP_LOCKOUT_TTL", "900"))  # 15 minutes
    OTP_COOLDOWN = int(os.getenv("OTP_COOLDOWN", "60"))         # 60 seconds

    # Mail
    MAIL_ENABLED = os.getenv("MAIL_ENABLED", "False").lower() == "true"
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").lower() == "true"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "")
