"""
Mock Redis client for local development.
Uses in-memory dictionary instead of actual Redis server.
Auto-expires keys with TTL just like real Redis.
"""

import time
import threading
from datetime import datetime, timedelta


class MockRedis:
    """In-memory Redis mock with TTL support."""

    def __init__(self):
        self._store = {}
        self._expiry = {}
        self._lock = threading.Lock()
        self._start_cleanup()

    def _start_cleanup(self):
        """Background thread to clean up expired keys."""
        def cleanup():
            while True:
                time.sleep(5)
                now = time.time()
                with self._lock:
                    expired = [
                        k for k, v in self._expiry.items() if v < now
                    ]
                    for k in expired:
                        self._store.pop(k, None)
                        self._expiry.pop(k, None)

        thread = threading.Thread(target=cleanup, daemon=True)
        thread.start()

    def setex(self, key, ttl, value):
        """Set key with TTL (seconds)."""
        with self._lock:
            self._store[key] = value
            self._expiry[key] = time.time() + ttl

    def get(self, key):
        """Get value by key."""
        with self._lock:
            if key not in self._store:
                return None
            if time.time() > self._expiry.get(key, 0):
                del self._store[key]
                del self._expiry[key]
                return None
            return self._store[key]

    def exists(self, key):
        """Check if key exists."""
        return self.get(key) is not None

    def delete(self, *keys):
        """Delete one or more keys."""
        with self._lock:
            for key in keys:
                self._store.pop(key, None)
                self._expiry.pop(key, None)

    def ttl(self, key):
        """Get TTL in seconds."""
        with self._lock:
            if key not in self._store:
                return -2
            remaining = self._expiry.get(key, 0) - time.time()
            return max(-1, int(remaining))

    def flushdb(self):
        """Clear all keys."""
        with self._lock:
            self._store.clear()
            self._expiry.clear()

    def pipeline(self, transaction=True):
        """Return a pipeline (simple list collector for mocking)."""
        return MockRedis._Pipeline(self)

    class _Pipeline:
        def __init__(self, redis_client):
            self.redis = redis_client
            self.commands = []

        def setex(self, key, ttl, value):
            self.commands.append(('setex', key, ttl, value))
            return self

        def execute(self):
            for cmd in self.commands:
                if cmd[0] == 'setex':
                    self.redis.setex(cmd[1], cmd[2], cmd[3])
            return True

    def ping(self):
        """Ping (always returns True)."""
        return True


# Create single instance
_mock_redis = MockRedis()


def get_mock_redis():
    """Get the mock Redis instance."""
    return _mock_redis
