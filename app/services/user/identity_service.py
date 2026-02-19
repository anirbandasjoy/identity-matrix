"""
Identity service.
Handles identity management operations.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.identity import Identity
from app.config.constants import IdentityType
from app.repositories.user.identity_repository import IdentityRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.core.security import PasswordManager
from app.utils.exceptions import (
    NotFoundException,
    ConflictException,
    ValidationException
)
from app.schemas.user.identity_schema import (
    EmailIdentityCreate,
    PhoneIdentityCreate,
    UsernameIdentityCreate
)
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class IdentityService:
    """
    Service for identity management.

    Handles:
    - Adding identities (email, phone, username)
    - Identity verification
    - Setting primary identity
    - Removing identities
    """

    def __init__(
        self,
        identity_repo: IdentityRepository,
        activity_repo: ActivityRepository
    ):
        self.identity_repo = identity_repo
        self.activity_repo = activity_repo

    async def get_user_identities(
        self,
        user_id: UUID
    ) -> List[Identity]:
        """Get all identities for a user."""
        return await self.identity_repo.get_user_identities(user_id)

    async def add_email_identity(
        self,
        user_id: UUID,
        data: EmailIdentityCreate
    ) -> Identity:
        """
        Add email identity to user.

        Args:
            user_id: User ID
            data: Email identity data

        Returns:
            Created identity

        Raises:
            ConflictException: If email already exists
        """
        if await self.identity_repo.email_exists(data.email):
            raise ConflictException("Email already registered")

        identity = Identity(
            user_id=user_id,
            identity_type=IdentityType.EMAIL,
            identifier=data.email.lower(),
            password_hash=PasswordManager.hash_password(data.password) if data.password else None,
            is_verified=False,
            is_primary=data.is_primary
        )

        identity = await self.identity_repo.create(identity)

        # Set as primary if requested
        if data.is_primary:
            await self.identity_repo.set_primary(user_id, identity.id)

        logger.info(f"Added email identity for user {user_id}")

        return identity

    async def add_phone_identity(
        self,
        user_id: UUID,
        data: PhoneIdentityCreate
    ) -> Identity:
        """
        Add phone identity to user.

        Args:
            user_id: User ID
            data: Phone identity data

        Returns:
            Created identity

        Raises:
            ConflictException: If phone already exists
        """
        if await self.identity_repo.phone_exists(data.phone):
            raise ConflictException("Phone already registered")

        identity = Identity(
            user_id=user_id,
            identity_type=IdentityType.PHONE,
            identifier=data.phone,
            password_hash=PasswordManager.hash_password(data.password) if data.password else None,
            is_verified=False,
            is_primary=data.is_primary
        )

        identity = await self.identity_repo.create(identity)

        if data.is_primary:
            await self.identity_repo.set_primary(user_id, identity.id)

        logger.info(f"Added phone identity for user {user_id}")

        return identity

    async def add_username_identity(
        self,
        user_id: UUID,
        data: UsernameIdentityCreate
    ) -> Identity:
        """
        Add username identity to user.

        Args:
            user_id: User ID
            data: Username identity data

        Returns:
            Created identity

        Raises:
            ConflictException: If username already exists
        """
        if await self.identity_repo.username_exists(data.username):
            raise ConflictException("Username already taken")

        identity = Identity(
            user_id=user_id,
            identity_type=IdentityType.USERNAME,
            identifier=data.username.lower(),
            password_hash=PasswordManager.hash_password(data.password) if data.password else None,
            is_verified=False,
            is_primary=data.is_primary
        )

        identity = await self.identity_repo.create(identity)

        if data.is_primary:
            await self.identity_repo.set_primary(user_id, identity.id)

        logger.info(f"Added username identity for user {user_id}")

        return identity

    async def verify_identity(
        self,
        identity_id: UUID
    ) -> Identity:
        """
        Mark identity as verified.

        Args:
            identity_id: Identity ID

        Returns:
            Verified identity

        Raises:
            NotFoundException: If identity not found
        """
        identity = await self.identity_repo.verify_identity(identity_id)

        if not identity:
            raise NotFoundException(f"Identity {identity_id} not found")

        logger.info(f"Identity {identity_id} verified")

        return identity

    async def set_primary_identity(
        self,
        user_id: UUID,
        identity_id: UUID
    ) -> Identity:
        """
        Set primary identity for user.

        Args:
            user_id: User ID
            identity_id: Identity ID

        Returns:
            Updated identity

        Raises:
            NotFoundException: If identity not found
            ValidationException: If identity doesn't belong to user
        """
        identity = await self.identity_repo.get_by_id(identity_id)

        if not identity or identity.user_id != user_id:
            raise NotFoundException(f"Identity {identity_id} not found")

        success = await self.identity_repo.set_primary(user_id, identity_id)

        if not success:
            raise ValidationException("Failed to set primary identity")

        logger.info(f"Identity {identity_id} set as primary for user {user_id}")

        return identity

    async def remove_identity(
        self,
        user_id: UUID,
        identity_id: UUID
    ) -> bool:
        """
        Remove an identity from user.

        Args:
            user_id: User ID
            identity_id: Identity ID

        Returns:
            True if removed

        Raises:
            NotFoundException: If identity not found
            ValidationException: If trying to remove primary/only identity
        """
        identity = await self.identity_repo.get_by_id(identity_id)

        if not identity or identity.user_id != user_id:
            raise NotFoundException(f"Identity {identity_id} not found")

        # Check if it's the primary identity
        if identity.is_primary:
            raise ValidationException("Cannot remove primary identity")

        # Check if it's the only identity
        identity_count = await self.identity_repo.count_user_identities(user_id)
        if identity_count <= 1:
            raise ValidationException("Cannot remove the only identity")

        await self.identity_repo.delete(identity)

        logger.info(f"Identity {identity_id} removed from user {user_id}")

        return True

    async def send_verification_code(
        self,
        identity_id: UUID
    ) -> bool:
        """
        Send verification code for identity.

        Args:
            identity_id: Identity ID

        Returns:
            True if sent
        """
        identity = await self.identity_repo.get_by_id(identity_id)

        if not identity:
            raise NotFoundException(f"Identity {identity_id} not found")

        if identity.is_verified:
            raise ValidationException("Identity already verified")

        # Generate code
        from app.core.security import VerificationCodeManager

        code = VerificationCodeManager.generate_code()
        expiry = VerificationCodeManager.generate_expiration()

        # TODO: Send code via email/SMS
        # For now, just log it
        logger.info(f"Verification code for {identity.identifier}: {code}")

        return True


__all__ = ["IdentityService"]
