"""
UserRole model - Junction table for User-Role many-to-many.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class UserRole(Base):
    """
    UserRole model - Junction table for User-Role.

    Defines which roles are assigned to which users.
    Supports role expiration and tracking who granted the role.

    Attributes:
        id: Unique identifier
        user_id: Reference to User
        role_id: Reference to Role
        granted_by: User who granted this role
        granted_at: When the role was granted
        expires_at: Optional expiration timestamp
        created_at: Creation timestamp
    """

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role_id: Mapped[UUID] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    granted_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.utcnow()
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="user_roles",
        foreign_keys=[user_id],
        lazy="selectin"
    )
    role = relationship(
        "Role",
        back_populates="user_roles",
        lazy="selectin"
    )
    granter = relationship(
        "User",
        foreign_keys=[granted_by],
        lazy="selectin"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uq_user_role"),
    )

    # Properties
    @property
    def is_expired(self) -> bool:
        """
        Check if role assignment is expired.

        Returns:
            True if expired
        """
        if self.expires_at is None:
            return False
        from app.utils.helpers import DateTimeHelper
        return DateTimeHelper.is_expired(self.expires_at)

    @property
    def is_active(self) -> bool:
        """
        Check if role assignment is active.

        Returns:
            True if active
        """
        return not self.is_expired

    # Methods
    def renew(self, expires_at: datetime) -> None:
        """
        Renew role assignment with new expiration.

        Args:
            expires_at: New expiration timestamp
        """
        self.expires_at = expires_at

    def revoke(self) -> None:
        """Revoke role assignment by setting expiration to now."""
        from app.utils.helpers import DateTimeHelper
        self.expires_at = DateTimeHelper.now_utc()

    @classmethod
    def create(cls, user_id: UUID, role_id: UUID, granted_by: Optional[UUID] = None, expires_at: Optional[datetime] = None):
        """
        Create a new user role assignment.

        Args:
            user_id: User UUID
            role_id: Role UUID
            granted_by: User who is granting the role
            expires_at: Optional expiration timestamp

        Returns:
            UserRole instance
        """
        return cls(
            user_id=user_id,
            role_id=role_id,
            granted_by=granted_by,
            expires_at=expires_at
        )

    def __repr__(self) -> str:
        """String representation."""
        return f"UserRole(user_id={self.user_id}, role_id={self.role_id}, expires_at={self.expires_at})"
