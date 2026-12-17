import logging

import redis
from redis.exceptions import RedisError

from app.config import settings

logger = logging.getLogger(__name__)


class Cache:
    """Thin Redis wrapper that swallows RedisError so cache outages never fail requests."""

    def __init__(self, client: redis.Redis) -> None:
        self._client = client

    def get(self, key: str) -> str | None:
        try:
            value = self._client.get(key)
            return str(value) if value is not None else None
        except RedisError as exc:
            logger.warning("Redis GET failed for key %s: %s", key, exc)
            return None

    def set(self, key: str, value: str, ttl: int) -> None:
        try:
            self._client.set(key, value, ex=ttl)
        except RedisError as exc:
            logger.warning("Redis SET failed for key %s: %s", key, exc)

    def delete(self, key: str) -> None:
        try:
            self._client.delete(key)
        except RedisError as exc:
            logger.warning("Redis DELETE failed for key %s: %s", key, exc)


_redis_client = redis.Redis.from_url(
    settings.REDIS_URL,
    socket_connect_timeout=0.5,
    socket_timeout=0.5,
    decode_responses=True,
)
_cache = Cache(_redis_client)


def get_cache() -> Cache:
    """FastAPI dependency returning the shared Cache instance."""
    return _cache
