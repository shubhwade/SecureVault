"""
MongoDB client via PyMongo with fallback to mock for local development.
Handles connection, database selection, and index creation.
"""

from pymongo import MongoClient, ASCENDING
import logging
from app.config.settings import Config

logger = logging.getLogger(__name__)

# Try real MongoDB first
try:
    _client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=2000)
    _client.admin.command("ping")
    db = _client[Config.MONGO_DB_NAME]
    logger.info("✓ Using real MongoDB connection")
except Exception as e:
    logger.warning(f"MongoDB unavailable ({e}), using in-memory mock")
    from app.config.mock_mongo import get_mock_mongo_db
    db = get_mock_mongo_db(Config.MONGO_DB_NAME)
    _client = None

# Collections
users_collection = db["users"]
audit_collection = db["audit_logs"]


def init_indexes():
    """Create necessary indexes on first run."""
    try:
        users_collection.create_index([("username", ASCENDING)], unique=True)
        users_collection.create_index([("email", ASCENDING)], unique=True)
        audit_collection.create_index([("timestamp", ASCENDING)])
        logger.info("✓ MongoDB indexes created")
    except Exception as e:
        logger.warning(f"Could not create indexes: {e}")


def check_mongo_health():
    """Verify MongoDB is reachable."""
    try:
        if _client:
            _client.admin.command("ping")
        return True
    except Exception:
        return False
