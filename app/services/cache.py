import json
import logging
from typing import Any

import redis

from app.services.redis_guard import RedisGuard

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(self, client: Any, ttl_seconds: int) -> None:
        self.client = client
        self.ttl_seconds = ttl_seconds

    def get_json(self, key: str) -> Any | None:
        if self.client is None:
            return None
        try:
            raw = self.client.get(key)
        except Exception as exc:
            logger.warning("Redis cache read failed for %s (%s)", key, exc.__class__.__name__)
            return None
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Ignoring corrupt cache entry for %s", key)
            return None

    def set_json(self, key: str, value: Any) -> None:
        if self.client is None:
            return
        try:
            self.client.setex(key, self.ttl_seconds, json.dumps(value))
        except Exception as exc:
            logger.warning("Redis cache write failed for %s (%s)", key, exc.__class__.__name__)

    def invalidate_user_tasks(self, user_id: int) -> None:
        if self.client is None:
            return
        pattern = f"taskflow:tasks:{user_id}:*"
        try:
            keys = list(self.client.scan_iter(match=pattern))
            if keys:
                self.client.delete(*keys)
        except Exception as exc:
            logger.warning(
                "Redis cache invalidation failed for user %s (%s)",
                user_id,
                exc.__class__.__name__,
            )


def connect_redis(url: str) -> RedisGuard:
    client = RedisGuard(
        redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    )
    try:
        client.ping()
        logger.info("Connected to Redis")
    except Exception as exc:
        logger.warning("Redis is unavailable (%s). Continuing without it for now.", exc.__class__.__name__)
    return client


def task_list_cache_key(
    user_id: int,
    status: str | None,
    page: int,
    page_size: int,
    sort_by: str,
    order: str,
) -> str:
    status_part = status or "all"
    return f"taskflow:tasks:{user_id}:{status_part}:{page}:{page_size}:{sort_by}:{order}"
