"""
Profile service.
Handles profile management operations.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.profile import Profile
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.media.avatar_repository import AvatarRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.exceptions import NotFoundException
from app.schemas.user.profile_schema import (
    ProfileCreate,
    ProfileUpdate,
    PreferencesUpdate
)
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class ProfileService:
    """
    Service for profile management.

    Handles:
    - Profile creation
    - Profile updates
    - Avatar management
    - Preferences updates
    """

    def __init__(
        self,
        profile_repo: ProfileRepository,
        avatar_repo: AvatarRepository,
        activity_repo: ActivityRepository
    ):
        self.profile_repo = profile_repo
        self.avatar_repo = avatar_repo
        self.activity_repo = activity_repo

    async def get_profile(
        self,
        user_id: UUID
    ) -> Profile:
        """
        Get user profile.

        Args:
            user_id: User ID

        Returns:
            Profile

        Raises:
            NotFoundException: If profile not found
        """
        return await self.profile_repo.get_by_user_id_or_fail(user_id)

    async def create_profile(
        self,
        user_id: UUID,
        data: ProfileCreate
    ) -> Profile:
        """
        Create profile for user.

        Args:
            user_id: User ID
            data: Profile data

        Returns:
            Created profile

        Raises:
            ConflictException: If profile already exists
        """
        existing = await self.profile_repo.get_by_user_id(user_id)

        if existing:
            from app.utils.exceptions import ConflictException
            raise ConflictException("Profile already exists")

        profile = Profile(
            user_id=user_id,
            display_name=data.display_name,
            first_name=data.first_name,
            last_name=data.last_name,
            bio=data.bio,
            locale=data.locale,
            timezone=data.timezone,
            language=data.language
        )

        profile = await self.profile_repo.create(profile)

        logger.info(f"Created profile for user {user_id}")

        return profile

    async def update_profile(
        self,
        user_id: UUID,
        data: ProfileUpdate
    ) -> Profile:
        """
        Update user profile.

        Args:
            user_id: User ID
            data: Update data

        Returns:
            Updated profile

        Raises:
            NotFoundException: If profile not found
        """
        profile = await self.profile_repo.get_by_user_id_or_fail(user_id)

        updates = data.model_dump(exclude_unset=True)

        for key, value in updates.items():
            if value is not None and hasattr(profile, key):
                setattr(profile, key, value)

        profile = await self.profile_repo.update(profile)

        logger.info(f"Updated profile for user {user_id}")

        return profile

    async def update_preferences(
        self,
        user_id: UUID,
        data: PreferencesUpdate
    ) -> Profile:
        """
        Update user preferences.

        Args:
            user_id: User ID
            data: Preferences data

        Returns:
            Updated profile
        """
        profile = await self.profile_repo.get_by_user_id_or_fail(user_id)

        updates = data.model_dump(exclude_unset=True)

        profile = await self.profile_repo.update_preferences(
            user_id,
            **updates
        )

        logger.info(f"Updated preferences for user {user_id}")

        return profile

    async def set_avatar(
        self,
        user_id: UUID,
        avatar_id: UUID
    ) -> Profile:
        """
        Set avatar for user profile.

        Args:
            user_id: User ID
            avatar_id: Avatar ID

        Returns:
            Updated profile

        Raises:
            NotFoundException: If profile or avatar not found
        """
        # Verify avatar exists
        avatar = await self.avatar_repo.get_by_id(avatar_id)
        if not avatar or not avatar.is_active:
            raise NotFoundException(f"Avatar {avatar_id} not found")

        profile = await self.profile_repo.set_avatar(user_id, avatar_id)

        logger.info(f"Set avatar {avatar_id} for user {user_id}")

        return profile

    async def remove_avatar(
        self,
        user_id: UUID
    ) -> Profile:
        """
        Remove avatar from user profile.

        Args:
            user_id: User ID

        Returns:
            Updated profile
        """
        profile = await self.profile_repo.set_avatar(user_id, None)

        logger.info(f"Removed avatar for user {user_id}")

        return profile

    async def search_profiles(
        self,
        search_term: str,
        offset: int = 0,
        limit: int = 20
    ) -> tuple[list[Profile], int]:
        """
        Search profiles by name.

        Args:
            search_term: Search term
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            Tuple of (profiles, total)
        """
        profiles = await self.profile_repo.search_by_name(
            search_term=search_term,
            offset=offset,
            limit=limit
        )

        # Get total count
        all_profiles = await self.profile_repo.search_by_name(
            search_term=search_term,
            offset=0,
            limit=10000
        )

        return profiles, len(all_profiles)


__all__ = ["ProfileService"]
