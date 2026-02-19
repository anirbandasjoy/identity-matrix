"""
RefreshToken model - Refresh token management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class RefreshToken(Base):
    """
    RefreshToken model - JWT refresh token management.

    Stores refresh tokens for token refresh flow.
    Refresh tokens are stored in database for revocation capability.

    Attributes:
        id: Unique identifier
        user_id: Reference to User
        device_id: Reference to Device
        token: Hashed refresh token
        expires_at: Token expiration timestamp
        created_at: Token creation timestamp
        revoked_at: Token revocation timestamp
        revoked_by: User who revoked the token
        is_revoked: Whether token is revoked
    """

    # Foreign keys
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    device_id: Mapped[UUID] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Token (hashed)
    token: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )

    # Expiration
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    # Revocation
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    revoked_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    is_revoked: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="refresh_tokens",
        foreign_keys=[user_id],
        lazy="selectin"
    )
    device = relationship(
        "Device",
        back_populates="refresh_tokens",
        lazy="selectin"
    )
    sessions = relationship(
        "Session",
        back_populates="refresh_token",
        lazy="selectin"
    )

    # Indexes
    __table_args__ = (
        Index("ix_refresh_token_user_active", "user_id", "is_revoked"),
    )

    # Properties
    @property
    def is_expired(self) -> bool:
        """
        Check if token is expired.

        Returns:
            True if token is expired
        """
        from app.utils.helpers import DateTimeHelper
        return DateTimeHelper.is_expired(self.expires_at)

    @property
    def is_valid(self) -> bool:
        """
        Check if token is valid (not revoked and not expired).

        Returns:
            True if token is valid
        """
        return not self.is_revoked and not self.is_expired

    @property
    def time_remaining(self) -> int:
        """
        Get time remaining until expiration.

        Returns:
            Remaining seconds
        """
        from app.utils.helpers import DateTimeHelper
        delta = DateTimeHelper.time_remaining(self.expires_at)
        return int(delta.total_seconds())

    # Methods
    def revoke(self, revoked_by: Optional[UUID] = None) -> None:
        """
        Revoke the token.

        Args:
            revoked_by: User who is revoking the token
        """
        from app.utils.helpers import DateTimeHelper
        self.is_revoked = True
        self.revoked_at = DateTimeHelper.now_utc()
        self.revoked_by = revoked_by

    def verify_token(self, token_hash: str) -> bool:
        """
        Verify if provided token hash matches.

        Args:
            token_hash: Hashed token to verify

        Returns:
            True if token matches and is valid
        """
        return self.token == token_hash and self.is_valid

    @classmethod
    def create(cls, user_id: UUID, device_id: UUID, token: str, expires_at: datetime):
        """
        Create a new refresh token.

        Args:
            user_id: User UUID
            device_id: Device UUID
            token: Hashed refresh token
            expires_at: Expiration timestamp

        Returns:
            RefreshToken instance
        """
        return cls(
            user_id=user_id,
            device_id=device_id,
            token=token,
            expires_at=expires_at,
            is_revoked=False
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"RefreshToken(id={self.id}, user_id={self.user_id}, "
            f"is_revoked={self.is_revoked}, expires_at={self.expires_at})"
        )
