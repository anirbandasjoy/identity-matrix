"""
Session model - User session management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Session(Base):
    """
    Session model - User session management.

    Tracks active user sessions for security and management.
    Each login creates a new session.

    Attributes:
        id: Unique identifier
        user_id: Reference to User
        device_id: Reference to Device (nullable for legacy sessions)
        token_id: Reference to RefreshToken
        ip_address: IP address of session
        user_agent: User agent string
        login_at: Login timestamp
        logout_at: Logout timestamp (if logged out)
        last_activity_at: Last activity timestamp
        is_active: Whether session is active
        location_data: Geolocation data (JSONB)
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    # Foreign keys
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    device_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("devices.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    token_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("refresh_tokens.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Session info
    ip_address: Mapped[str] = mapped_column(
        String(45),
        nullable=False
    )
    user_agent: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Timestamps
    login_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    logout_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True
    )

    # Location data
    location_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="sessions",
        lazy="selectin"
    )
    device = relationship(
        "Device",
        back_populates="sessions",
        lazy="selectin"
    )
    refresh_token = relationship(
        "RefreshToken",
        back_populates="sessions",
        lazy="selectin"
    )

    # Indexes
    __table_args__ = (
        Index("ix_session_user_active", "user_id", "is_active"),
    )

    # Properties
    @property
    def duration(self) -> Optional[int]:
        """
        Get session duration in seconds.

        Returns:
            Duration in seconds or None if session is active
        """
        if self.logout_at:
            return int((self.logout_at - self.login_at).total_seconds())
        return None

    @property
    def is_expired(self) -> bool:
        """
        Check if session is expired.

        Returns:
            True if session is expired
        """
        if not self.is_active:
            return True

        from app.config.settings import settings
        from app.utils.helpers import DateTimeHelper

        expire_at = DateTimeHelper.add_hours(
            self.login_at,
            settings.SESSION_EXPIRE_HOURS
        )

        return DateTimeHelper.is_expired(expire_at)

    @property
    def idle_time(self) -> int:
        """
        Get idle time in seconds.

        Returns:
            Idle time in seconds
        """
        from app.utils.helpers import DateTimeHelper
        now = DateTimeHelper.now_utc()
        return int((now - self.last_activity_at).total_seconds())

    # Methods
    def update_activity(self) -> None:
        """Update last activity timestamp."""
        from app.utils.helpers import DateTimeHelper
        self.last_activity_at = DateTimeHelper.now_utc()

    def terminate(self) -> None:
        """Terminate session."""
        from app.utils.helpers import DateTimeHelper
        self.is_active = False
        self.logout_at = DateTimeHelper.now_utc()

    def is_valid(self) -> bool:
        """
        Check if session is valid (active and not expired).

        Returns:
            True if session is valid
        """
        return self.is_active and not self.is_expired

    @classmethod
    def create(cls, user_id: UUID, device_id: UUID, ip_address: str, user_agent: str):
        """
        Create a new session.

        Args:
            user_id: User UUID
            device_id: Device UUID
            ip_address: IP address
            user_agent: User agent string

        Returns:
            Session instance
        """
        from app.utils.helpers import DateTimeHelper

        now = DateTimeHelper.now_utc()

        return cls(
            user_id=user_id,
            device_id=device_id,
            ip_address=ip_address,
            user_agent=user_agent,
            login_at=now,
            last_activity_at=now,
            is_active=True
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"Session(id={self.id}, user_id={self.user_id}, "
            f"is_active={self.is_active})"
        )
