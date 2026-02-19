"""
Role model - RBAC role definitions.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Role(Base):
    """
    Role model - RBAC role definitions.

    Defines roles that can be assigned to users.
    Roles have hierarchical levels for permission inheritance.

    Attributes:
        id: Unique identifier
        name: Human-readable role name
        slug: URL-friendly role identifier (unique)
        description: Role description
        level: Hierarchy level (higher = more permissions)
        is_system: Whether this is a system role (cannot be deleted)
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    slug: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        index=True
    )
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    # Relationships
    user_roles = relationship(
        "UserRole",
        back_populates="role",
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    role_permissions = relationship(
        "RolePermission",
        back_populates="role",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    # Properties
    @property
    def permissions(self):
        """Get all permissions for this role."""
        from app.models.rbac.permission import Permission
        return [
            rp.permission for rp in self.role_permissions
            if rp.permission
        ]

    # Methods
    def add_permission(self, permission_id: UUID) -> "RolePermission":
        """
        Add permission to role.

        Args:
            permission_id: Permission UUID

        Returns:
            RolePermission instance
        """
        from app.models.rbac.role_permission import RolePermission
        return RolePermission(
            role_id=self.id,
            permission_id=permission_id
        )

    def remove_permission(self, permission_id: UUID) -> None:
        """
        Remove permission from role.

        Args:
            permission_id: Permission UUID
        """
        for rp in self.role_permissions:
            if rp.permission_id == permission_id:
                self.role_permissions.remove(rp)
                break

    def has_permission(self, resource: str, action: str) -> bool:
        """
        Check if role has specific permission.

        Args:
            resource: Resource name
            action: Action name

        Returns:
            True if role has permission
        """
        return any(
            rp.permission and rp.permission.resource == resource
            and rp.permission.action == action
            for rp in self.role_permissions
        )

    def __repr__(self) -> str:
        """String representation."""
        return f"Role(id={self.id}, name={self.name}, slug={self.slug}, level={self.level})"
