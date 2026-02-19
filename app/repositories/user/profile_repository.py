"""
Profile repository.
Handles profile data access operations.
"""

from typing import Optional, List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.profile import Profile
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class ProfileRepository(GenericRepository[Profile]):
    """Repository for Profile model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Profile)

    async def get_by_user_id(
        self,
        user_id: UUID
    ) -> Optional[Profile]:
        """
        Get profile by user ID.

        Args:
            user_id: User ID

        Returns:
            Profile or None
        """
        return await self.find_one(user_id=user_id)

    async def get_by_user_id_or_fail(
        self,
        user_id: UUID
    ) -> Profile:
        """
        Get profile by user ID or raise exception.

        Args:
            user_id: User ID

        Returns:
            Profile

        Raises:
            NotFoundException: If profile not found
        """
        profile = await self.get_by_user_id(user_id)
        if profile is None:
            from app.utils.exceptions import NotFoundException
            raise NotFoundException(f"Profile for user {user_id} not found")
        return profile

    async def search_by_name(
        self,
        search_term: str,
        offset: int = 0,
        limit: int = 20
    ) -> List[Profile]:
        """
        Search profiles by name.

        Args:
            search_term: Search term
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of matching profiles
        """
        return await self.search(
            search_term=search_term,
            search_fields=["display_name", "first_name", "last_name"],
            offset=offset,
            limit=limit
        )

    async def update_partial(
        self,
        user_id: UUID,
        **updates
    ) -> Optional[Profile]:
        """
        Partially update profile.

        Args:
            user_id: User ID
            **updates: Fields to update

        Returns:
            Updated profile or None
        """
        profile = await self.get_by_user_id(user_id)
        if profile:
            for key, value in updates.items():
                if hasattr(profile, key) and value is not None:
                    setattr(profile, key, value)
            await self.update(profile)
        return profile

    async def set_avatar(
        self,
        user_id: UUID,
        avatar_id: Optional[UUID]
    ) -> Optional[Profile]:
        """
        Set avatar for profile.

        Args:
            user_id: User ID
            avatar_id: Avatar ID (None to remove)

        Returns:
            Updated profile or None
        """
        return await self.update_partial(user_id, avatar_id=avatar_id)

    async def get_by_avatar_id(
        self,
        avatar_id: UUID
    ) -> List[Profile]:
        """
        Get all profiles using an avatar.

        Args:
            avatar_id: Avatar ID

        Returns:
            List of profiles
        """
        return await self.find(avatar_id=avatar_id)

    async def update_preferences(
        self,
        user_id: UUID,
        locale: Optional[str] = None,
        timezone: Optional[str] = None,
        language: Optional[str] = None
    ) -> Optional[Profile]:
        """
        Update user preferences.

        Args:
            user_id: User ID
            locale: Locale
            timezone: Timezone
            language: Language

        Returns:
            Updated profile or None
        """
        updates = {}
        if locale:
            updates["locale"] = locale
        if timezone:
            updates["timezone"] = timezone
        if language:
            updates["language"] = language

        return await self.update_partial(user_id, **updates)


__all__ = ["ProfileRepository"]
