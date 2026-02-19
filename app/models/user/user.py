"""
User model - Core existence layer.
This is the center of the 3-layer architecture.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, JSON
from sqlalchemy.dialects.postgresql import ENUM as PGEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin
from app.config.constants import UserStatus

# Create PostgreSQL ENUM for user status
user_status_enum = PGEnum(
    UserStatus,
    name="user_status",
    create_type=True
)


class User(Base, SoftDeleteMixin):
    """
    User model - System existence layer.

    This is the CORE of the 3-layer architecture:
    - USER: System existence (this model)
    - IDENTITY: Login methods (email, phone, OAuth, etc.)
    - PROFILE: Human/business info

    The User model contains NO business-specific information.
    It only tracks the system existence of a user.

    Attributes:
        id: Unique identifier
        status: User status (active, suspended, soft_deleted, terminated)
        metadata: Additional metadata in JSONB
        deleted_at: Soft delete timestamp
        deleted_by: User who performed soft delete
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """

    # Status field
    status: Mapped[UserStatus] = mapped_column(
        user_status_enum,
        default=UserStatus.ACTIVE,
        nullable=False,
        index=True
    )

    # Additional metadata (JSONB) - renamed from metadata to meta_data
    meta_data: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    # Relationships
    identities = relationship(
        "Identity",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    profile = relationship(
        "Profile",
        back_populates="user",
        uselist=False,
        lazy="selectin",
        cascade="all, delete-orphan"
    )

    devices = relationship(
        "Device",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    sessions = relationship(
        "Session",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    refresh_tokens = relationship(
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    user_roles = relationship(
        "UserRole",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    attributes = relationship(
        "UserAttribute",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    activities = relationship(
        "Activity",
        back_populates="actor",
        foreign_keys="Activity.actor_user_id",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    # Properties
    @property
    def is_active(self) -> bool:
        """Check if user is active."""
        return self.status == UserStatus.ACTIVE

    @property
    def is_suspended(self) -> bool:
        """Check if user is suspended."""
        return self.status == UserStatus.SUSPENDED

    @property
    def is_deleted(self) -> bool:
        """Check if user is soft deleted."""
        return self.deleted_at is not None

    @property
    def is_terminated(self) -> bool:
        """Check if user is terminated."""
        return self.status == UserStatus.TERMINATED

    def can_login(self) -> bool:
        """
        Check if user can login.

        Returns:
            True if user can login
        """
        return self.is_active and not self.is_deleted

    def activate(self) -> None:
        """Activate user account."""
        self.status = UserStatus.ACTIVE

    def suspend(self) -> None:
        """Suspend user account."""
        self.status = UserStatus.SUSPENDED

    def terminate(self) -> None:
        """Terminate user account (final state)."""
        self.status = UserStatus.TERMINATED

    def __repr__(self) -> str:
        """String representation."""
        return f"User(id={self.id}, status={self.status.value})"
