"""
RolePermission model - Junction table for Role-Permission many-to-many.
"""

from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class RolePermission(Base):
    """
    RolePermission model - Junction table for Role-Permission.

    Defines which permissions are assigned to which roles.

    Attributes:
        id: Unique identifier
        role_id: Reference to Role
        permission_id: Reference to Permission
        created_at: Creation timestamp
    """

    role_id: Mapped[UUID] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    permission_id: Mapped[UUID] = mapped_column(
        ForeignKey("permissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Relationships
    role = relationship(
        "Role",
        back_populates="role_permissions",
        lazy="selectin"
    )
    permission = relationship(
        "Permission",
        back_populates="role_permissions",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"RolePermission(role_id={self.role_id}, permission_id={self.permission_id})"
