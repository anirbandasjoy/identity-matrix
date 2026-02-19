"""
Token service.
Handles JWT token creation, validation, and management.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from uuid import UUID

from jose import JWTError

from app.config.settings import settings
from app.core.security import TokenManager, PasswordManager
from app.repositories.user.refresh_token_repository import RefreshTokenRepository
from app.repositories.user.session_repository import SessionRepository
from app.utils.exceptions import (
    UnauthorizedException,
    InvalidTokenException,
    ExpiredTokenException
)
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class TokenService:
    """
    Service for token management.

    Handles:
    - Access token creation
    - Refresh token creation and storage
    - Token validation
    - Token revocation
    """

    def __init__(
        self,
        refresh_token_repo: RefreshTokenRepository,
        session_repo: SessionRepository
    ):
        self.refresh_token_repo = refresh_token_repo
        self.session_repo = session_repo

    async def create_access_token(
        self,
        user_id: UUID,
        permissions: List[str],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT access token.

        Args:
            user_id: User ID
            permissions: List of user permissions
            expires_delta: Custom expiration time

        Returns:
            Encoded JWT access token
        """
        return TokenManager.create_access_token(
            user_id=user_id,
            permissions=permissions,
            expires_delta=expires_delta
        )

    async def create_refresh_token(
        self,
        user_id: UUID,
        device_id: UUID,
        expires_delta: Optional[timedelta] = None
    ) -> tuple[str, str]:
        """
        Create a refresh token and store in database.

        Args:
            user_id: User ID
            device_id: Device ID
            expires_delta: Custom expiration time

        Returns:
            Tuple of (payload_token, hashed_token)
        """
        # Create token payload
        token_payload = TokenManager.create_refresh_token(
            user_id=user_id,
            device_id=device_id,
            expires_delta=expires_delta
        )

        # Store in database
        refresh_token = await self.refresh_token_repo.create_token(
            user_id=user_id,
            device_id=device_id,
            token_payload=token_payload,
            expires_delta=expires_delta
        )

        # Return payload and hash
        hashed_token = TokenManager.hash_refresh_token(token_payload)

        logger.info(f"Created refresh token for user {user_id}, device {device_id}")

        return token_payload, hashed_token

    async def validate_access_token(
        self,
        token: str
    ) -> Dict[str, Any]:
        """
        Validate an access token.

        Args:
            token: JWT access token

        Returns:
            Token payload

        Raises:
            InvalidTokenException: If token is invalid
            ExpiredTokenException: If token is expired
        """
        try:
            payload = TokenManager.decode_token(token)

            # Check if it's an access token
            if payload.get("type") != "access":
                raise InvalidTokenException("Invalid token type")

            # Check expiration
            exp = payload.get("exp")
            if exp:
                expiry = datetime.fromtimestamp(exp)
                if expiry < datetime.utcnow():
                    raise ExpiredTokenException("Token has expired")

            return payload

        except JWTError as e:
            logger.warning(f"Token validation error: {e}")
            raise InvalidTokenException("Invalid token")

    async def validate_refresh_token(
        self,
        token_payload: str
    ) -> Optional[UUID]:
        """
        Validate a refresh token.

        Args:
            token_payload: Refresh token payload

        Returns:
            User ID if valid, None otherwise
        """
        import json

        try:
            # Parse JSON payload
            payload = json.loads(token_payload)

            # Verify it's a refresh token
            if payload.get("type") != "refresh":
                return None

            # Check expiration
            exp = payload.get("exp")
            if exp and datetime.fromtimestamp(exp) < datetime.utcnow():
                return None

            # Check if token exists and is valid in database
            hashed_token = TokenManager.hash_refresh_token(token_payload)
            is_valid = await self.refresh_token_repo.is_valid(hashed_token)

            if is_valid:
                return UUID(payload["sub"])

            return None

        except (json.JSONDecodeError, KeyError, ValueError):
            return None

    async def refresh_access_token(
        self,
        refresh_token_payload: str,
        user_permissions: List[str],
        new_expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Refresh an access token using refresh token.

        Args:
            refresh_token_payload: Refresh token payload
            user_permissions: User's current permissions
            new_expires_delta: Custom expiration for new access token

        Returns:
            New access token

        Raises:
            InvalidTokenException: If refresh token is invalid
        """
        # Validate refresh token
        user_id = await self.validate_refresh_token(refresh_token_payload)

        if not user_id:
            raise InvalidTokenException("Invalid or expired refresh token")

        # Create new access token
        access_token = await self.create_access_token(
            user_id=user_id,
            permissions=user_permissions,
            expires_delta=new_expires_delta
        )

        logger.info(f"Refreshed access token for user {user_id}")

        return access_token

    async def rotate_refresh_token(
        self,
        old_token_payload: str,
        new_expires_delta: Optional[timedelta] = None
    ) -> tuple[str, str]:
        """
        Rotate a refresh token.

        Args:
            old_token_payload: Old refresh token payload
            new_expires_delta: Custom expiration

        Returns:
            Tuple of (new_token_payload, new_hashed_token)
        """
        # Get hashed token
        old_hashed = TokenManager.hash_refresh_token(old_token_payload)

        # Get old token from database
        old_token = await self.refresh_token_repo.get_by_token(old_hashed)

        if not old_token:
            raise InvalidTokenException("Invalid refresh token")

        # Create new token
        new_payload, new_hashed = await self.create_refresh_token(
            user_id=old_token.user_id,
            device_id=old_token.device_id,
            expires_delta=new_expires_delta
        )

        # Revoke old token
        await self.refresh_token_repo.revoke_token(old_token.id)

        logger.info(f"Rotated refresh token for user {old_token.user_id}")

        return new_payload, new_hashed

    async def revoke_refresh_token(
        self,
        token_payload: str,
        revoked_by: Optional[UUID] = None
    ) -> bool:
        """
        Revoke a refresh token.

        Args:
            token_payload: Refresh token payload
            revoked_by: User who is revoking

        Returns:
            True if revoked
        """
        hashed_token = TokenManager.hash_refresh_token(token_payload)

        token = await self.refresh_token_repo.get_by_token(hashed_token)

        if token:
            await self.refresh_token_repo.revoke_token_by_hash(hashed_token, revoked_by)
            logger.info(f"Revoked refresh token for user {token.user_id}")
            return True

        return False

    async def revoke_all_user_tokens(
        self,
        user_id: UUID,
        revoked_by: Optional[UUID] = None
    ) -> int:
        """
        Revoke all refresh tokens for a user.

        Args:
            user_id: User ID
            revoked_by: User who is revoking

        Returns:
            Number of tokens revoked
        """
        count = await self.refresh_token_repo.revoke_all_user_tokens(user_id, revoked_by)

        logger.info(f"Revoked {count} tokens for user {user_id}")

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
            revoked_by: User who is revoking

        Returns:
            Number of tokens revoked
        """
        count = await self.refresh_token_repo.revoke_device_tokens(
            user_id=user_id,
            device_id=device_id,
            revoked_by=revoked_by
        )

        logger.info(f"Revoked {count} tokens for device {device_id}")

        return count

    def extract_user_id(self, token: str) -> UUID:
        """
        Extract user ID from access token.

        Args:
            token: JWT access token

        Returns:
            User ID

        Raises:
            InvalidTokenException: If token is invalid
        """
        try:
            return TokenManager.extract_user_id(token)
        except (JWTError, KeyError, ValueError) as e:
            logger.error(f"Failed to extract user ID from token: {e}")
            raise InvalidTokenException("Invalid token")

    def extract_permissions(self, token: str) -> List[str]:
        """
        Extract permissions from access token.

        Args:
            token: JWT access token

        Returns:
            List of permissions
        """
        try:
            payload = TokenManager.decode_token(token)
            return payload.get("permissions", [])
        except (JWTError, KeyError):
            return []


__all__ = ["TokenService"]
