"""
Identity repository.
Handles identity data access operations.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.constants import IdentityType
from app.models.user.identity import Identity
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class IdentityRepository(GenericRepository[Identity]):
    """Repository for Identity model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Identity)

    async def get_by_identifier(
        self,
        identifier: str,
        identity_type: Optional[IdentityType] = None
    ) -> Optional[Identity]:
        """
        Get identity by identifier (email/phone/username).

        Args:
            identifier: The identifier value
            identity_type: Optional type filter

        Returns:
            Identity or None
        """
        stmt = select(Identity).where(Identity.identifier == identifier)

        if identity_type:
            stmt = stmt.where(Identity.identity_type == identity_type)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_identities(
        self,
        user_id: UUID,
        identity_type: Optional[IdentityType] = None
    ) -> List[Identity]:
        """
        Get all identities for a user.

        Args:
            user_id: User ID
            identity_type: Optional type filter

        Returns:
            List of identities
        """
        filters = {"user_id": user_id}
        if identity_type:
            filters["identity_type"] = identity_type

        return await self.get_all(filters=filters)

    async def get_primary_identity(
        self,
        user_id: UUID
    ) -> Optional[Identity]:
        """
        Get user's primary identity.

        Args:
            user_id: User ID

        Returns:
            Primary identity or None
        """
        return await self.find_one_or_fail(user_id=user_id, is_primary=True)

    async def email_exists(
        self,
        email: str,
        exclude_user_id: Optional[UUID] = None
    ) -> bool:
        """
        Check if email exists.

        Args:
            email: Email to check
            exclude_user_id: Optional user ID to exclude

        Returns:
            True if email exists
        """
        stmt = select(Identity).where(
            and_(
                Identity.identity_type == IdentityType.EMAIL,
                Identity.identifier == email.lower()
            )
        )

        if exclude_user_id:
            stmt = stmt.where(Identity.user_id != exclude_user_id)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def phone_exists(
        self,
        phone: str,
        exclude_user_id: Optional[UUID] = None
    ) -> bool:
        """
        Check if phone exists.

        Args:
            phone: Phone to check
            exclude_user_id: Optional user ID to exclude

        Returns:
            True if phone exists
        """
        stmt = select(Identity).where(
            and_(
                Identity.identity_type == IdentityType.PHONE,
                Identity.identifier == phone
            )
        )

        if exclude_user_id:
            stmt = stmt.where(Identity.user_id != exclude_user_id)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def username_exists(
        self,
        username: str,
        exclude_user_id: Optional[UUID] = None
    ) -> bool:
        """
        Check if username exists.

        Args:
            username: Username to check
            exclude_user_id: Optional user ID to exclude

        Returns:
            True if username exists
        """
        stmt = select(Identity).where(
            and_(
                Identity.identity_type == IdentityType.USERNAME,
                Identity.identifier == username.lower()
            )
        )

        if exclude_user_id:
            stmt = stmt.where(Identity.user_id != exclude_user_id)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_by_oauth(
        self,
        provider: str,
        subject_id: str
    ) -> Optional[Identity]:
        """
        Get identity by OAuth info.

        Args:
            provider: OAuth provider name
            subject_id: OAuth user ID

        Returns:
            Identity or None
        """
        return await self.find_one(
            oauth_provider=provider,
            oauth_subject_id=subject_id
        )

    async def verify_identity(
        self,
        identity_id: UUID
    ) -> Optional[Identity]:
        """
        Mark identity as verified.

        Args:
            identity_id: Identity ID

        Returns:
            Updated identity or None
        """
        from app.utils.helpers import DateTimeHelper

        identity = await self.get_by_id(identity_id)
        if identity:
            identity.is_verified = True
            identity.last_verified_at = DateTimeHelper.now_utc()
            await self.update(identity)
        return identity

    async def set_primary(
        self,
        user_id: UUID,
        identity_id: UUID
    ) -> bool:
        """
        Set an identity as primary (unsets others).

        Args:
            user_id: User ID
            identity_id: Identity ID to set as primary

        Returns:
            True if successful
        """
        # Unset all primary identities for user
        identities = await self.get_user_identities(user_id)
        for identity in identities:
            if identity.is_primary:
                identity.is_primary = False
                await self.update(identity)

        # Set new primary
        identity = await self.get_by_id(identity_id)
        if identity and identity.user_id == user_id:
            identity.is_primary = True
            await self.update(identity)
            return True

        return False

    async def count_user_identities(
        self,
        user_id: UUID
    ) -> int:
        """
        Count identities for a user.

        Args:
            user_id: User ID

        Returns:
            Number of identities
        """
        return await self.count(filters={"user_id": user_id})


__all__ = ["IdentityRepository"]
