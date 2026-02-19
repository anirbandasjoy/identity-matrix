"""
Permission repository.
Handles permission data access operations.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rbac.permission import Permission
from app.models.rbac.role import Role
from app.models.rbac.role_permission import RolePermission
from app.models.rbac.user_role import UserRole
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class PermissionRepository(GenericRepository[Permission]):
    """Repository for Permission model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Permission)

    async def get_by_resource_action(
        self,
        resource: str,
        action: str
    ) -> Optional[Permission]:
        """
        Get permission by resource and action.

        Args:
            resource: Resource type
            action: Action

        Returns:
            Permission or None
        """
        return await self.find_one_or_fail(
            resource=resource,
            action=action
        )

    async def get_by_resource(
        self,
        resource: str
    ) -> List[Permission]:
        """
        Get all permissions for a resource.

        Args:
            resource: Resource type

        Returns:
            List of permissions
        """
        return await self.find(resource=resource)

    async def get_user_permissions(
        self,
        user_id: UUID
    ) -> List[Permission]:
        """
        Get all permissions for a user via roles.

        Args:
            user_id: User ID

        Returns:
            List of unique permissions
        """
        # Get permissions through user's roles
        stmt = select(Permission).join(
            RolePermission, Permission.id == RolePermission.permission_id
        ).join(
            Role, RolePermission.role_id == Role.id
        ).join(
            UserRole, Role.id == UserRole.role_id
        ).where(
            UserRole.user_id == user_id
        ).distinct()

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_permission_strings(
        self,
        user_id: UUID
    ) -> List[str]:
        """
        Get user permissions as strings (resource:action).

        Args:
            user_id: User ID

        Returns:
            List of permission strings
        """
        permissions = await self.get_user_permissions(user_id)
        return [f"{p.resource}:{p.action}" for p in permissions]

    async def check_permission(
        self,
        user_id: UUID,
        resource: str,
        action: str
    ) -> bool:
        """
        Check if user has specific permission.

        Args:
            user_id: User ID
            resource: Resource type
            action: Action

        Returns:
            True if user has permission
        """
        # Check direct permission
        stmt = select(Permission).join(
            RolePermission, Permission.id == RolePermission.permission_id
        ).join(
            Role, RolePermission.role_id == Role.id
        ).join(
            UserRole, Role.id == UserRole.role_id
        ).where(
            and_(
                UserRole.user_id == user_id,
                Permission.resource == resource,
                Permission.action == action
            )
        ).limit(1)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_permissions_by_role(
        self,
        role_id: UUID
    ) -> List[Permission]:
        """
        Get all permissions for a role.

        Args:
            role_id: Role ID

        Returns:
            List of permissions
        """
        stmt = select(Permission).join(
            RolePermission, Permission.id == RolePermission.permission_id
        ).where(
            RolePermission.role_id == role_id
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_resource_actions(
        self,
        resource: str
    ) -> List[str]:
        """
        Get all actions for a resource.

        Args:
            resource: Resource type

        Returns:
            List of actions
        """
        permissions = await self.get_by_resource(resource)
        return [p.action for p in permissions]

    async def get_all_resources(
        self
    ) -> List[str]:
        """
        Get all unique resources.

        Returns:
            List of resource names
        """
        stmt = select(Permission.resource).distinct()

        result = await self.session.execute(stmt)
        return [r[0] for r in result.all()]

    async def create_permission(
        self,
        resource: str,
        action: str,
        description: Optional[str] = None
    ) -> Permission:
        """
        Create a new permission.

        Args:
            resource: Resource type
            action: Action
            description: Optional description

        Returns:
            Created permission
        """
        permission = Permission(
            resource=resource,
            action=action,
            description=description
        )

        return await self.create(permission)

    async def get_or_create(
        self,
        resource: str,
        action: str,
        description: Optional[str] = None
    ) -> Permission:
        """
        Get or create permission.

        Args:
            resource: Resource type
            action: Action
            description: Optional description

        Returns:
            Permission
        """
        permission = await self.find_one(
            resource=resource,
            action=action
        )

        if not permission:
            permission = await self.create_permission(
                resource=resource,
                action=action,
                description=description
            )

        return permission


__all__ = ["PermissionRepository"]
