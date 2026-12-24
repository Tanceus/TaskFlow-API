import threading
import time
from typing import Any

import redis

OUTAGE_ERRORS = (redis.ConnectionError, redis.TimeoutError, OSError)


class RedisGuard:
    """Skips Redis for a short time after it becomes unreachable.

    Without this, every Redis call in a request waits for its own connection failure.
    When the pause ends, one call tries Redis again while the others keep skipping it.
    """

    def __init__(self, client: Any, pause_seconds: float = 30) -> None:
        self._client = client
        self._pause_seconds = pause_seconds
        self._retry_at: float | None = None
        self._lock = threading.Lock()

    def _call(self, operation) -> Any:
        with self._lock:
            if self._retry_at is not None:
                now = time.monotonic()
                if now < self._retry_at:
                    raise redis.ConnectionError("Redis is paused after a connection failure")
                self._retry_at = now + self._pause_seconds
        try:
            result = operation()
        except OUTAGE_ERRORS:
            with self._lock:
                self._retry_at = time.monotonic() + self._pause_seconds
            raise
        with self._lock:
            self._retry_at = None
        return result

    def ping(self) -> bool:
        return self._call(lambda: self._client.ping())

    def get(self, key: str) -> Any:
        return self._call(lambda: self._client.get(key))

    def setex(self, key: str, ttl: int, value: str) -> Any:
        return self._call(lambda: self._client.setex(key, ttl, value))

    def delete(self, *keys: str) -> int:
        return self._call(lambda: self._client.delete(*keys))

    def scan_iter(self, match: str | None = None) -> list[str]:
        # Read the whole scan here, so a failure part-way through is noticed.
        return self._call(lambda: list(self._client.scan_iter(match=match)))

    def incr(self, key: str) -> int:
        return self._call(lambda: self._client.incr(key))

    def ttl(self, key: str) -> int:
        return self._call(lambda: self._client.ttl(key))

    def expire(self, key: str, ttl: int) -> bool:
        return self._call(lambda: self._client.expire(key, ttl))
