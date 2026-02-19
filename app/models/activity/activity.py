"""
Activity model - Activity logging for audit trail.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Activity(Base):
    """
    Activity model - Activity logging for audit trail.

    Tracks all user and system activities for security and compliance.
    This provides a complete audit trail of all actions.

    Attributes:
        id: Unique identifier
        actor_user_id: User who performed the action (nullable for system actions)
        action: Action performed (e.g., user.login, admin.user.suspend)
        resource_type: Type of resource affected
        resource_id: ID of resource affected
        meta_data: Additional context about the activity
        ip_address: IP address of the actor
        user_agent: User agent string
        created_at: When the activity occurred
    """

    # Actor (who performed the action)
    actor_user_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Action
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    # Resource affected
    resource_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True
    )
    resource_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Additional context
    meta_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Request info
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Relationships
    actor = relationship(
        "User",
        back_populates="activities",
        foreign_keys=[actor_user_id],
        lazy="selectin"
    )
    resource = relationship(
        "User",
        foreign_keys=[resource_id],
        lazy="selectin"
    )

    # Indexes
    __table_args__ = (
        Index("ix_activity_actor_action", "actor_user_id", "action"),
        Index("ix_activity_resource", "resource_type", "resource_id"),
    )

    # Methods
    @classmethod
    def create(
        cls,
        action: str,
        actor_user_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        meta_data: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """
        Create a new activity log.

        Args:
            action: Action performed
            actor_user_id: User who performed the action
            resource_type: Type of resource affected
            resource_id: ID of resource affected
            meta_data: Additional context
            ip_address: IP address
            user_agent: User agent string

        Returns:
            Activity instance
        """
        return cls(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            meta_data=meta_data,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"Activity(id={self.id}, action={self.action}, "
            f"actor={self.actor_user_id}, resource={self.resource_type}:{self.resource_id})"
        )
