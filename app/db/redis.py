"""
Redis connection management and utilities.
"""

import json
from typing import Any, Optional, Union

from redis import asyncio as aioredis
from redis.asyncio import Redis, ConnectionPool
from redis.exceptions import RedisError

from app.config.settings import settings
from app.config.logging_config import get_logger

logger = get_logger(__name__)


# ========== Connection Pool ==========
class RedisManager:
    """
    Manager for Redis connections and operations.
    """

    _pool: Optional[ConnectionPool] = None
    _client: Optional[Redis] = None

    @classmethod
    async def get_client(cls) -> Redis:
        """
        Get or create Redis client.

        Returns:
            Redis client instance
        """
        if cls._client is None:
            await cls.connect()
        return cls._client

    @classmethod
    async def connect(cls):
        """Establish Redis connection pool."""
        if cls._client is not None:
            return

        try:
            # Create connection pool
            cls._pool = ConnectionPool.from_url(
                settings.REDIS_URL,
                max_connections=settings.REDIS_MAX_CONNECTIONS,
                socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
                decode_responses=settings.REDIS_DECODE_RESPONSES
            )

            # Create client
            cls._client = Redis(
                connection_pool=cls._pool
            )

            # Test connection
            await cls._client.ping()
            logger.info("Redis connection established successfully")

        except RedisError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    @classmethod
    async def close(cls):
        """Close Redis connections."""
        if cls._client is not None:
            await cls._client.close()
            cls._client = None
        if cls._pool is not None:
            await cls._pool.disconnect()
            cls._pool = None
        logger.info("Redis connections closed")

    @classmethod
    async def ping(cls) -> bool:
        """
        Check Redis connection.

        Returns:
            True if connection is alive
        """
        try:
            client = await cls.get_client()
            await client.ping()
            return True
        except RedisError as e:
            logger.error(f"Redis ping failed: {e}")
            return False


# ========== Redis Cache Service ==========
class CacheService:
    """
    Service for caching operations using Redis.
    """

    def __init__(self, client: Optional[Redis] = None):
        """
        Initialize cache service.

        Args:
            client: Optional Redis client (creates new if not provided)
        """
        self.client = client

    async def get_client(self) -> Redis:
        """Get Redis client."""
        if self.client is None:
            self.client = await RedisManager.get_client()
        return self.client

    # ========== Basic Operations ==========

    async def get(
        self,
        key: str
    ) -> Optional[str]:
        """
        Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        try:
            client = await self.get_client()
            value = await client.get(key)
            return value
        except RedisError as e:
            logger.error(f"Cache get error for key '{key}': {e}")
            return None

    async def set(
        self,
        key: str,
        value: str,
        expire: Optional[int] = None
    ) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            expire: Expiration time in seconds

        Returns:
            True if successful
        """
        try:
            client = await self.get_client()
            if expire:
                await client.setex(key, expire, value)
            else:
                await client.set(key, value)
            return True
        except RedisError as e:
            logger.error(f"Cache set error for key '{key}': {e}")
            return False

    async def delete(self, key: str) -> bool:
        """
        Delete key from cache.

        Args:
            key: Cache key

        Returns:
            True if key was deleted
        """
        try:
            client = await self.get_client()
            result = await client.delete(key)
            return result > 0
        except RedisError as e:
            logger.error(f"Cache delete error for key '{key}': {e}")
            return False

    async def exists(self, key: str) -> bool:
        """
        Check if key exists in cache.

        Args:
            key: Cache key

        Returns:
            True if key exists
        """
        try:
            client = await self.get_client()
            result = await client.exists(key)
            return result > 0
        except RedisError as e:
            logger.error(f"Cache exists error for key '{key}': {e}")
            return False

    async def expire(self, key: str, seconds: int) -> bool:
        """
        Set expiration time for key.

        Args:
            key: Cache key
            seconds: Expiration time in seconds

        Returns:
            True if successful
        """
        try:
            client = await self.get_client()
            await client.expire(key, seconds)
            return True
        except RedisError as e:
            logger.error(f"Cache expire error for key '{key}': {e}")
            return False

    async def ttl(self, key: str) -> int:
        """
        Get time to live for key.

        Args:
            key: Cache key

        Returns:
            TTL in seconds (-1 if no expiry, -2 if key doesn't exist)
        """
        try:
            client = await self.get_client()
            return await client.ttl(key)
        except RedisError as e:
            logger.error(f"Cache TTL error for key '{key}': {e}")
            return -2

    # ========== JSON Operations ==========

    async def get_json(
        self,
        key: str
    ) -> Optional[Any]:
        """
        Get JSON value from cache.

        Args:
            key: Cache key

        Returns:
            Decoded JSON value or None
        """
        try:
            value = await self.get(key)
            if value:
                return json.loads(value)
            return None
        except (json.JSONDecodeError, RedisError) as e:
            logger.error(f"Cache get_json error for key '{key}': {e}")
            return None

    async def set_json(
        self,
        key: str,
        value: Any,
        expire: Optional[int] = None
    ) -> bool:
        """
        Set JSON value in cache.

        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            expire: Expiration time in seconds

        Returns:
            True if successful
        """
        try:
            json_value = json.dumps(value)
            return await self.set(key, json_value, expire)
        except (TypeError, RedisError) as e:
            logger.error(f"Cache set_json error for key '{key}': {e}")
            return False

    # ========== Hash Operations ==========

    async def hget(
        self,
        name: str,
        key: str
    ) -> Optional[str]:
        """
        Get hash field value.

        Args:
            name: Hash name
            key: Field key

        Returns:
            Field value or None
        """
        try:
            client = await self.get_client()
            value = await client.hget(name, key)
            return value
        except RedisError as e:
            logger.error(f"Cache hget error for '{name}.{key}': {e}")
            return None

    async def hset(
        self,
        name: str,
        key: str,
        value: str
    ) -> bool:
        """
        Set hash field value.

        Args:
            name: Hash name
            key: Field key
            value: Field value

        Returns:
            True if successful
        """
        try:
            client = await self.get_client()
            await client.hset(name, key, value)
            return True
        except RedisError as e:
            logger.error(f"Cache hset error for '{name}.{key}': {e}")
            return False

    async def hgetall(
        self,
        name: str
    ) -> dict:
        """
        Get all hash fields.

        Args:
            name: Hash name

        Returns:
            Dictionary of all fields
        """
        try:
            client = await self.get_client()
            value = await client.hgetall(name)
            return value
        except RedisError as e:
            logger.error(f"Cache hgetall error for '{name}': {e}")
            return {}

    async def hdel(
        self,
        name: str,
        *keys: str
    ) -> bool:
        """
        Delete hash fields.

        Args:
            name: Hash name
            *keys: Field keys to delete

        Returns:
            True if successful
        """
        try:
            client = await self.get_client()
            await client.hdel(name, *keys)
            return True
        except RedisError as e:
            logger.error(f"Cache hdel error for '{name}': {e}")
            return False

    # ========== List Operations ==========

    async def lpush(
        self,
        name: str,
        *values: str
    ) -> int:
        """
        Push values to left of list.

        Args:
            name: List name
            *values: Values to push

        Returns:
            New list length
        """
        try:
            client = await self.get_client()
            return await client.lpush(name, *values)
        except RedisError as e:
            logger.error(f"Cache lpush error for '{name}': {e}")
            return 0

    async def rpush(
        self,
        name: str,
        *values: str
    ) -> int:
        """
        Push values to right of list.

        Args:
            name: List name
            *values: Values to push

        Returns:
            New list length
        """
        try:
            client = await self.get_client()
            return await client.rpush(name, *values)
        except RedisError as e:
            logger.error(f"Cache rpush error for '{name}': {e}")
            return 0

    async def lrange(
        self,
        name: str,
        start: int = 0,
        end: int = -1
    ) -> list:
        """
        Get range of list elements.

        Args:
            name: List name
            start: Start index
            end: End index

        Returns:
            List of values
        """
        try:
            client = await self.get_client()
            return await client.lrange(name, start, end)
        except RedisError as e:
            logger.error(f"Cache lrange error for '{name}': {e}")
            return []

    # ========== Set Operations ==========

    async def sadd(
        self,
        name: str,
        *values: str
    ) -> int:
        """
        Add members to set.

        Args:
            name: Set name
            *values: Values to add

        Returns:
            Number of new members added
        """
        try:
            client = await self.get_client()
            return await client.sadd(name, *values)
        except RedisError as e:
            logger.error(f"Cache sadd error for '{name}': {e}")
            return 0

    async def smembers(
        self,
        name: str
    ) -> set:
        """
        Get all set members.

        Args:
            name: Set name

        Returns:
            Set of members
        """
        try:
            client = await self.get_client()
            return await client.smembers(name)
        except RedisError as e:
            logger.error(f"Cache smembers error for '{name}': {e}")
            return set()

    async def sismember(
        self,
        name: str,
        value: str
    ) -> bool:
        """
        Check if value is in set.

        Args:
            name: Set name
            value: Value to check

        Returns:
            True if value is in set
        """
        try:
            client = await self.get_client()
            return await client.sismember(name, value)
        except RedisError as e:
            logger.error(f"Cache sismember error for '{name}': {e}")
            return False

    # ========== Batch Operations ==========

    async def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Key pattern (e.g., "user:*")

        Returns:
            Number of keys deleted
        """
        try:
            client = await self.get_client()
            keys = []
            async for key in client.scan_iter(match=pattern):
                keys.append(key)
            if keys:
                return await client.delete(*keys)
            return 0
        except RedisError as e:
            logger.error(f"Cache delete_pattern error for '{pattern}': {e}")
            return 0

    async def get_multiple(self, keys: list[str]) -> dict[str, Optional[str]]:
        """
        Get multiple values from cache.

        Args:
            keys: List of cache keys

        Returns:
            Dictionary of key-value pairs
        """
        try:
            client = await self.get_client()
            values = await client.mget(keys)
            return dict(zip(keys, values))
        except RedisError as e:
            logger.error(f"Cache get_multiple error: {e}")
            return {key: None for key in keys}

    async def set_multiple(
        self,
        mapping: dict[str, str],
        expire: Optional[int] = None
    ) -> bool:
        """
        Set multiple values in cache.

        Args:
            mapping: Dictionary of key-value pairs
            expire: Expiration time in seconds

        Returns:
            True if successful
        """
        try:
            client = await self.get_client()
            await client.mset(mapping)
            if expire:
                for key in mapping.keys():
                    await client.expire(key, expire)
            return True
        except RedisError as e:
            logger.error(f"Cache set_multiple error: {e}")
            return False


# ========== Dependency Injection ==========
async def get_redis() -> Redis:
    """
    FastAPI dependency for getting Redis client.

    Usage:
        @app.get("/endpoint")
        async def endpoint(redis: Redis = Depends(get_redis)):
            ...
    """
    return await RedisManager.get_client()


async def get_cache_service() -> CacheService:
    """
    FastAPI dependency for getting cache service.

    Usage:
        @app.get("/endpoint")
        async def endpoint(cache: CacheService = Depends(get_cache_service)):
            ...
    """
    return CacheService()


# Export commonly used items
__all__ = [
    "RedisManager",
    "CacheService",
    "get_redis",
    "get_cache_service",
]
