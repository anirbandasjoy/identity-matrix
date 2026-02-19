"""
Cache service.
Handles Redis caching operations.
"""

from typing import Any, Optional, List
from uuid import UUID
import json

from app.db.redis import CacheService as RedisCacheService
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class CacheService:
    """
    Service for application caching.

    Handles:
    - User permission caching
    - Session data caching
    - Generic caching operations
    """

    def __init__(self, redis_client):
        self.redis = redis_client
        self.cache_prefix = "auth2x"

    def _make_key(self, *parts: str) -> str:
        """Create cache key."""
        return f"{self.cache_prefix}:{':'.join(parts)}"

    async def get_user_permissions(
        self,
        user_id: UUID
    ) -> Optional[List[str]]:
        """
        Get cached user permissions.

        Args:
            user_id: User ID

        Returns:
            List of permissions or None
        """
        key = self._make_key("user", str(user_id), "permissions")
        return await self.redis.get_json(key)

    async def set_user_permissions(
        self,
        user_id: UUID,
        permissions: List[str],
        ttl: int = 3600
    ) -> bool:
        """
        Cache user permissions.

        Args:
            user_id: User ID
            permissions: List of permissions
            ttl: Time to live in seconds

        Returns:
            True if cached
        """
        key = self._make_key("user", str(user_id), "permissions")
        return await self.redis.set_json(key, permissions, ttl)

    async def invalidate_user_cache(
        self,
        user_id: UUID
    ) -> bool:
        """
        Invalidate all cache for a user.

        Args:
            user_id: User ID

        Returns:
            True if invalidated
        """
        pattern = self._make_key("user", str(user_id), "*")
        return await self.redis.delete_pattern(pattern)

    async def get_session_data(
        self,
        session_id: UUID
    ) -> Optional[dict]:
        """
        Get cached session data.

        Args:
            session_id: Session ID

        Returns:
            Session data or None
        """
        key = self._make_key("session", str(session_id))
        return await self.redis.get_json(key)

    async def set_session_data(
        self,
        session_id: UUID,
        data: dict,
        ttl: int = 7200
    ) -> bool:
        """
        Cache session data.

        Args:
            session_id: Session ID
            data: Session data
            ttl: Time to live

        Returns:
            True if cached
        """
        key = self._make_key("session", str(session_id))
        return await self.redis.set_json(key, data, ttl)

    async def delete_session(
        self,
        session_id: UUID
    ) -> bool:
        """Delete cached session."""
        key = self._make_key("session", str(session_id))
        return await self.redis.delete(key)

    async def get(
        self,
        key: str
    ) -> Optional[Any]:
        """Get value from cache."""
        cache_key = self._make_key(key)
        return await self.redis.get(cache_key)

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = 3600
    ) -> bool:
        """Set value in cache."""
        cache_key = self._make_key(key)
        return await self.redis.set(cache_key, value, ttl)

    async def delete(
        self,
        key: str
    ) -> bool:
        """Delete key from cache."""
        cache_key = self._make_key(key)
        return await self.redis.delete(cache_key)

    async def exists(
        self,
        key: str
    ) -> bool:
        """Check if key exists."""
        cache_key = self._make_key(key)
        return await self.redis.exists(cache_key)

    async def increment(
        self,
        key: str,
        amount: int = 1
    ) -> int:
        """Increment counter."""
        cache_key = self._make_key(key)
        return await self.redis.increment(cache_key, amount)

    async def expire(
        self,
        key: str,
        ttl: int
    ) -> bool:
        """Set expiry on key."""
        cache_key = self._make_key(key)
        return await self.redis.expire(cache_key, ttl)


__all__ = ["CacheService"]
