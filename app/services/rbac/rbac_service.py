"""
RBAC service.
Handles Role-Based Access Control operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rbac.role import Role
from app.models.rbac.permission import Permission
from app.repositories.rbac.role_repository import RoleRepository
from app.repositories.rbac.permission_repository import PermissionRepository
from app.repositories.rbac.user_role_repository import UserRoleRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.exceptions import NotFoundException, ConflictException, ValidationException
from app.schemas.rbac.rbac_schema import (
    RoleCreate,
    RoleUpdate,
    PermissionCreate,
    AssignRoleRequest
)
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class RoleService:
    """
    Service for role management.

    Handles:
    - Role CRUD
    - Role-permission assignments
    - User role assignments
    """

    def __init__(
        self,
        role_repo: RoleRepository,
        permission_repo: PermissionRepository,
        user_role_repo: UserRoleRepository,
        activity_repo: ActivityRepository
    ):
        self.role_repo = role_repo
        self.permission_repo = permission_repo
        self.user_role_repo = user_role_repo
        self.activity_repo = activity_repo

    async def get_role(self, role_id: UUID) -> Role:
        """Get role by ID."""
        role = await self.role_repo.get_by_id(role_id)
        if not role:
            raise NotFoundException(f"Role {role_id} not found")
        return role

    async def get_role_by_slug(self, slug: str) -> Role:
        """Get role by slug."""
        role = await self.role_repo.get_by_slug(slug)
        if not role:
            raise NotFoundException(f"Role {slug} not found")
        return role

    async def list_roles(
        self,
        offset: int = 0,
        limit: int = 50
    ) -> tuple[List[Role], int]:
        """List all roles."""
        total = await self.role_repo.count()
        roles = await self.role_repo.get_all(offset=offset, limit=limit)
        return roles, total

    async def create_role(
        self,
        data: RoleCreate,
        created_by: UUID
    ) -> Role:
        """
        Create a new role.

        Args:
            data: Role data
            created_by: User creating role

        Returns:
            Created role
        """
        # Check if slug exists
        if await self.role_repo.exists_where(slug=data.slug):
            raise ConflictException(f"Role with slug '{data.slug}' already exists")

        # Generate slug if not provided
        slug = data.slug or data.name.lower().replace(" ", "-")

        role = Role(
            name=data.name,
            slug=slug,
            description=data.description,
            level=data.level,
            is_system=False
        )

        role = await self.role_repo.create(role)

        # Assign permissions
        if data.permission_ids:
            await self.role_repo.bulk_assign_permissions(role.id, data.permission_ids)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=created_by,
            action="admin.role.create",
            resource_type="role",
            resource_id=role.id
        )

        logger.info(f"Created role {role.id} ({role.name})")

        return role

    async def update_role(
        self,
        role_id: UUID,
        data: RoleUpdate,
        updated_by: UUID
    ) -> Role:
        """
        Update role.

        Args:
            role_id: Role ID
            data: Update data
            updated_by: User updating role

        Returns:
            Updated role
        """
        role = await self.get_role(role_id)

        if role.is_system:
            raise ValidationException("Cannot modify system roles")

        updates = data.model_dump(exclude_unset=True)

        for key, value in updates.items():
            if hasattr(role, key):
                setattr(role, key, value)

        role = await self.role_repo.update(role)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=updated_by,
            action="admin.role.update",
            resource_type="role",
            resource_id=role.id
        )

        return role

    async def delete_role(
        self,
        role_id: UUID,
        deleted_by: UUID
    ) -> bool:
        """
        Delete a role.

        Args:
            role_id: Role ID
            deleted_by: User deleting role

        Returns:
            True if deleted
        """
        role = await self.get_role(role_id)

        if role.is_system:
            raise ValidationException("Cannot delete system roles")

        # Revoke all user assignments
        await self.user_role_repo.revoke_all_user_roles(role_id)

        # Delete role
        await self.role_repo.delete(role)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=deleted_by,
            action="admin.role.delete",
            resource_type="role",
            resource_id=role_id
        )

        logger.info(f"Deleted role {role_id}")

        return True

    async def assign_permission_to_role(
        self,
        role_id: UUID,
        permission_id: UUID,
        assigned_by: UUID
    ) -> bool:
        """
        Assign permission to role.

        Args:
            role_id: Role ID
            permission_id: Permission ID
            assigned_by: User assigning

        Returns:
            True if assigned
        """
        await self.role_repo.assign_permission(role_id, permission_id)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=assigned_by,
            action="admin.role.assign_permission",
            resource_type="role",
            resource_id=role_id
        )

        return True

    async def revoke_permission_from_role(
        self,
        role_id: UUID,
        permission_id: UUID,
        revoked_by: UUID
    ) -> bool:
        """
        Revoke permission from role.

        Args:
            role_id: Role ID
            permission_id: Permission ID
            revoked_by: User revoking

        Returns:
            True if revoked
        """
        success = await self.role_repo.revoke_permission(role_id, permission_id)

        if success:
            await self.activity_repo.log_activity(
                user_id=revoked_by,
                action="admin.role.revoke_permission",
                resource_type="role",
                resource_id=role_id
            )

        return success

    async def get_role_permissions(
        self,
        role_id: UUID
    ) -> List[Permission]:
        """Get all permissions for a role."""
        return await self.role_repo.get_permissions(role_id)

    async def assign_role_to_user(
        self,
        user_id: UUID,
        data: AssignRoleRequest,
        granted_by: UUID
    ) -> bool:
        """
        Assign role to user.

        Args:
            user_id: User ID
            data: Assignment data
            granted_by: Admin user

        Returns:
            True if assigned
        """
        await self.user_role_repo.assign_role(
            user_id=user_id,
            role_id=data.role_id,
            granted_by=granted_by,
            expires_at=data.expires_at
        )

        # Log activity
        await self.activity_repo.log_activity(
            user_id=granted_by,
            action="admin.user.assign_role",
            resource_type="user",
            resource_id=user_id
        )

        logger.info(f"Role {data.role_id} assigned to user {user_id}")

        return True

    async def revoke_role_from_user(
        self,
        user_id: UUID,
        role_id: UUID,
        revoked_by: UUID
    ) -> bool:
        """
        Revoke role from user.

        Args:
            user_id: User ID
            role_id: Role ID
            revoked_by: Admin user

        Returns:
            True if revoked
        """
        success = await self.user_role_repo.revoke_role(user_id, role_id)

        if success:
            await self.activity_repo.log_activity(
                user_id=revoked_by,
                action="admin.user.revoke_role",
                resource_type="user",
                resource_id=user_id
            )

        return success

    async def get_user_roles(
        self,
        user_id: UUID
    ) -> List[Role]:
        """Get all roles for a user."""
        user_roles = await self.user_role_repo.get_user_roles(user_id)
        return [ur.role for ur in user_roles if ur.role]


class PermissionService:
    """
    Service for permission management.

    Handles:
    - Permission CRUD
    - Permission checking
    """

    def __init__(
        self,
        permission_repo: PermissionRepository,
        activity_repo: ActivityRepository
    ):
        self.permission_repo = permission_repo
        self.activity_repo = activity_repo

    async def get_permission(
        self,
        permission_id: UUID
    ) -> Permission:
        """Get permission by ID."""
        return await self.permission_repo.get_by_id_or_fail(permission_id)

    async def list_permissions(
        self,
        offset: int = 0,
        limit: int = 50
    ) -> tuple[List[Permission], int]:
        """List all permissions."""
        total = await self.permission_repo.count()
        permissions = await self.permission_repo.get_all(
            offset=offset,
            limit=limit
        )
        return permissions, total

    async def create_permission(
        self,
        data: PermissionCreate,
        created_by: UUID
    ) -> Permission:
        """Create a new permission."""
        permission = await self.permission_repo.get_or_create(
            resource=data.resource,
            action=data.action,
            description=data.description
        )

        await self.activity_repo.log_activity(
            user_id=created_by,
            action="admin.permission.create",
            resource_type="permission",
            resource_id=permission.id
        )

        return permission

    async def get_user_permissions(
        self,
        user_id: UUID
    ) -> List[Permission]:
        """Get all permissions for a user."""
        return await self.permission_repo.get_user_permissions(user_id)

    async def get_user_permission_strings(
        self,
        user_id: UUID
    ) -> List[str]:
        """Get user permissions as strings."""
        return await self.permission_repo.get_user_permission_strings(user_id)

    async def check_permission(
        self,
        user_id: UUID,
        resource: str,
        action: str
    ) -> bool:
        """Check if user has permission."""
        return await self.permission_repo.check_permission(
            user_id=user_id,
            resource=resource,
            action=action
        )


class AccessService:
    """
    Service for access control.

    Handles:
    - Permission checking
    - Role checking
    - Access control logic
    """

    def __init__(
        self,
        permission_service: PermissionService,
        user_role_repo: UserRoleRepository
    ):
        self.permission_service = permission_service
        self.user_role_repo = user_role_repo

    async def can_access(
        self,
        user_id: UUID,
        resource: str,
        action: str
    ) -> bool:
        """
        Check if user can access resource with action.

        Args:
            user_id: User ID
            resource: Resource type
            action: Action to perform

        Returns:
            True if user has access
        """
        return await self.permission_service.check_permission(
            user_id=user_id,
            resource=resource,
            action=action
        )

    async def has_role(
        self,
        user_id: UUID,
        role_slug: str
    ) -> bool:
        """Check if user has role."""
        return await self.user_role_repo.has_role(user_id, role_slug)

    async def is_admin(
        self,
        user_id: UUID
    ) -> bool:
        """Check if user is admin."""
        return await self.has_role(user_id, "admin")

    async def is_moderator(
        self,
        user_id: UUID
    ) -> bool:
        """Check if user is moderator."""
        return await self.has_role(user_id, "moderator")


__all__ = [
    "RoleService",
    "PermissionService",
    "AccessService"
]
