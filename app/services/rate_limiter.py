import logging
import time
from typing import Any

logger = logging.getLogger(__name__)


class RateLimiter:
    """Fixed-window limiter. Redis is preferred; memory is the fallback."""

    def __init__(self) -> None:
        self._windows: dict[str, tuple[int, float]] = {}

    def allow(self, client: Any, key: str, limit: int, window_seconds: int) -> bool:
        if client is not None:
            try:
                return self._allow_redis(client, key, limit, window_seconds)
            except Exception as exc:
                logger.warning("Redis rate limit failed (%s). Using memory fallback.", exc.__class__.__name__)
        return self._allow_memory(key, limit, window_seconds)

    def _allow_redis(self, client: Any, key: str, limit: int, window_seconds: int) -> bool:
        current = int(client.incr(key))
        ttl = int(client.ttl(key))
        if current == 1 or ttl < 0:
            client.expire(key, window_seconds)
        return current <= limit

    def _allow_memory(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.monotonic()
        count, started = self._windows.get(key, (0, now))
        if now - started >= window_seconds:
            count = 0
            started = now
        count += 1
        self._windows[key] = (count, started)
        return count <= limit
