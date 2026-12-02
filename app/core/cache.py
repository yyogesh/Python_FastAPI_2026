"""A small Redis cache that never breaks the app.

If Redis is down or slow, every function quietly does nothing:
cache_get returns None (a cache miss) and the caller falls back to the database.
"""

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings

redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True, # Redis gives back normal text, not bytes
    socket_connect_timeout=1, # If Redis does not answer in 1 second, give up instead of hanging
)


async def cache_get(key: str) -> str | None:
    try:
        return await redis_client.get(key)
    except RedisError:
        return None


async def cache_set(key: str, value: str, ttl_seconds: int) -> None:
    try:
        await redis_client.set(key, value, ex=ttl_seconds)
    except RedisError:
        pass


async def cache_delete(key: str) -> None:
    try:
        await redis_client.delete(key)
    except RedisError:
        pass


async def cache_delete_prefix(prefix: str) -> None:
    try:
        keys = [key async for key in redis_client.scan_iter(match=f"{prefix}*")]
        if keys:
            await redis_client.delete(*keys)
    except RedisError:
        pass
