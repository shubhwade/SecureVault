"""
Redis client with connection pooling and graceful error handling.
Uses real Redis if available, falls back to mock for local development.
Used exclusively for OTP storage — never for permanent data.
"""

import redis
import logging
from app.config.settings import Config

logger = logging.getLogger(__name__)

# Try real Redis first
try:
    _pool = redis.ConnectionPool.from_url(
        Config.REDIS_URL,
        max_connections=20,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_keepalive=True,
    )
    _test_client = redis.Redis(connection_pool=_pool)
    _test_client.ping()
    redis_client = redis.Redis(connection_pool=_pool)
    logger.info("✓ Using real Redis connection")
except Exception as e:
    logger.warning(f"Redis unavailable ({e}), using in-memory mock")
    from app.config.mock_redis import get_mock_redis
    redis_client = get_mock_redis()


def check_redis_health():
    """Verify Redis is reachable. Returns True/False."""
    try:
        return redis_client.ping()
    except Exception:
        return False
