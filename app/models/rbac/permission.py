"""
Permission model - RBAC permission definitions.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Permission(Base):
    """
    Permission model - RBAC permission definitions.

    Defines granular permissions for resources and actions.
    Permissions follow the pattern: resource.action (e.g., users.view)

    Attributes:
        id: Unique identifier
        resource: Resource name (e.g., users, roles)
        action: Action name (e.g., view, create, update, delete)
        description: Permission description
        created_at: Creation timestamp
    """

    resource: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )
    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Relationships
    role_permissions = relationship(
        "RolePermission",
        back_populates="permission",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("resource", "action", name="uq_permission_resource_action"),
    )

    # Properties
    @property
    def full_name(self) -> str:
        """Get full permission name (resource.action)."""
        return f"{self.resource}.{self.action}"

    # Methods
    @classmethod
    def create(cls, resource: str, action: str, description: Optional[str] = None):
        """
        Create a new permission.

        Args:
            resource: Resource name
            action: Action name
            description: Optional description

        Returns:
            Permission instance
        """
        return cls(
            resource=resource.lower(),
            action=action.lower(),
            description=description
        )

    def __repr__(self) -> str:
        """String representation."""
        return f"Permission(id={self.id}, resource={self.resource}, action={self.action})"
