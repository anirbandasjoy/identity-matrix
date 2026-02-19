"""
Refresh Token repository.
Handles refresh token data access operations.
"""

from typing import Optional
from uuid import UUID
from datetime import datetime, timedelta

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.refresh_token import RefreshToken
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger
from app.config.settings import settings
from app.core.security import TokenManager

logger = get_logger(__name__)


class RefreshTokenRepository(GenericRepository[RefreshToken]):
    """Repository for RefreshToken model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, RefreshToken)

    async def get_by_token(
        self,
        hashed_token: str
    ) -> Optional[RefreshToken]:
        """
        Get refresh token by hashed value.

        Args:
            hashed_token: Hashed token value

        Returns:
            RefreshToken or None
        """
        return await self.find_one(token=hashed_token)

    async def get_active_token(
        self,
        user_id: UUID,
        device_id: UUID
    ) -> Optional[RefreshToken]:
        """
        Get active token for user and device.

        Args:
            user_id: User ID
            device_id: Device ID

        Returns:
            RefreshToken or None
        """
        stmt = select(RefreshToken).where(
            and_(
                RefreshToken.user_id == user_id,
                RefreshToken.device_id == device_id,
                RefreshToken.is_revoked == False
            )
        ).order_by(RefreshToken.created_at.desc())

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_tokens(
        self,
        user_id: UUID,
        include_revoked: bool = False
    ) -> list:
        """
        Get all tokens for a user.

        Args:
            user_id: User ID
            include_revoked: Include revoked tokens

        Returns:
            List of refresh tokens
        """
        filters = {"user_id": user_id}
        if not include_revoked:
            filters["is_revoked"] = False

        return await self.get_all(filters=filters)

    async def revoke_token(
        self,
        token_id: UUID,
        revoked_by: Optional[UUID] = None
    ) -> Optional[RefreshToken]:
        """
        Revoke a refresh token.

        Args:
            token_id: Token ID
            revoked_by: User who revoked

        Returns:
            Revoked token or None
        """
        from app.utils.helpers import DateTimeHelper

        token = await self.get_by_id(token_id)
        if token:
            token.is_revoked = True
            token.revoked_at = DateTimeHelper.now_utc()
            token.revoked_by = revoked_by
            await self.update(token)
        return token

    async def revoke_token_by_hash(
        self,
        hashed_token: str,
        revoked_by: Optional[UUID] = None
    ) -> Optional[RefreshToken]:
        """
        Revoke token by hash.

        Args:
            hashed_token: Hashed token
            revoked_by: User who revoked

        Returns:
            Revoked token or None
        """
        token = await self.get_by_token(hashed_token)
        if token:
            return await self.revoke_token(token.id, revoked_by)
        return None

    async def revoke_all_user_tokens(
        self,
        user_id: UUID,
        revoked_by: Optional[UUID] = None
    ) -> int:
        """
        Revoke all tokens for a user.

        Args:
            user_id: User ID
            revoked_by: User who revoked

        Returns:
            Number of tokens revoked
        """
        tokens = await self.get_user_tokens(user_id, include_revoked=False)

        count = 0
        for token in tokens:
            await self.revoke_token(token.id, revoked_by)
            count += 1

        return count

    async def revoke_device_tokens(
        self,
        user_id: UUID,
        device_id: UUID,
        revoked_by: Optional[UUID] = None
    ) -> int:
        """
        Revoke all tokens for a device.

        Args:
            user_id: User ID
            device_id: Device ID
            revoked_by: User who revoked

        Returns:
            Number of tokens revoked
        """
        tokens = await self.find(
            user_id=user_id,
            device_id=device_id,
            is_revoked=False
        )

        count = 0
        for token in tokens:
            await self.revoke_token(token.id, revoked_by)
            count += 1

        return count

    async def is_valid(
        self,
        hashed_token: str
    ) -> bool:
        """
        Check if token is valid.

        Args:
            hashed_token: Hashed token

        Returns:
            True if valid
        """
        token = await self.get_by_token(hashed_token)

        if not token or token.is_revoked:
            return False

        # Check expiration
        if token.expires_at and token.expires_at < datetime.utcnow():
            return False

        return True

    async def cleanup_expired_tokens(
        self,
        days: int = None
    ) -> int:
        """
        Clean up expired tokens.

        Args:
            days: Days to keep (default from settings)

        Returns:
            Number of tokens cleaned up
        """
        if days is None:
            days = settings.REFRESH_TOKEN_EXPIRE_DAYS + 7  # Keep 7 days extra

        cutoff = datetime.utcnow() - timedelta(days=days)

        stmt = select(RefreshToken).where(
            and_(
                RefreshToken.is_revoked == True,
                RefreshToken.revoked_at < cutoff
            )
        )

        result = await self.session.execute(stmt)
        tokens = result.scalars().all()

        count = 0
        for token in tokens:
            await self.delete(token)
            count += 1

        return count

    async def create_token(
        self,
        user_id: UUID,
        device_id: UUID,
        token_payload: str,
        expires_delta: Optional[timedelta] = None
    ) -> RefreshToken:
        """
        Create a new refresh token.

        Args:
            user_id: User ID
            device_id: Device ID
            token_payload: Token payload (will be hashed)
            expires_delta: Custom expiration

        Returns:
            Created refresh token
        """
        from app.utils.helpers import DateTimeHelper

        if expires_delta is None:
            expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

        hashed_token = TokenManager.hash_refresh_token(token_payload)

        token = RefreshToken(
            user_id=user_id,
            device_id=device_id,
            token=hashed_token,
            expires_at=DateTimeHelper.now_utc() + expires_delta
        )

        return await self.create(token)

    async def rotate_token(
        self,
        old_token_id: UUID,
        new_token_payload: str,
        expires_delta: Optional[timedelta] = None
    ) -> Optional[RefreshToken]:
        """
        Rotate refresh token.

        Args:
            old_token_id: Old token ID
            new_token_payload: New token payload
            expires_delta: Custom expiration

        Returns:
            New refresh token or None
        """
        old_token = await self.get_by_id(old_token_id)
        if not old_token:
            return None

        # Revoke old token
        await self.revoke_token(old_token_id)

        # Create new token
        return await self.create_token(
            user_id=old_token.user_id,
            device_id=old_token.device_id,
            token_payload=new_token_payload,
            expires_delta=expires_delta
        )


__all__ = ["RefreshTokenRepository"]
