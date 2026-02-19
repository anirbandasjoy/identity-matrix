"""
Role repository.
Handles role data access operations.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.rbac.role import Role
from app.models.rbac.permission import Permission
from app.models.rbac.role_permission import RolePermission
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class RoleRepository(GenericRepository[Role]):
    """Repository for Role model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Role)

    async def get_by_slug(
        self,
        slug: str
    ) -> Optional[Role]:
        """
        Get role by slug.

        Args:
            slug: Role slug

        Returns:
            Role or None
        """
        return await self.find_one(slug=slug)

    async def get_with_permissions(
        self,
        role_id: UUID
    ) -> Optional[Role]:
        """
        Get role with permissions loaded.

        Args:
            role_id: Role ID

        Returns:
            Role with permissions or None
        """
        stmt = select(Role).where(Role.id == role_id).options(selectinload(Role.permissions))

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_system_roles(
        self
    ) -> List[Role]:
        """
        Get all system roles.

        Returns:
            List of system roles
        """
        return await self.find(is_system=True)

    async def get_by_level(
        self,
        min_level: int,
        max_level: Optional[int] = None
    ) -> List[Role]:
        """
        Get roles by level range.

        Args:
            min_level: Minimum level
            max_level: Optional maximum level

        Returns:
            List of roles
        """
        stmt = select(Role).where(Role.level >= min_level)

        if max_level is not None:
            stmt = stmt.where(Role.level <= max_level)

        stmt = stmt.order_by(Role.level.asc())

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_highest_level_role(
        self,
        user_id: UUID
    ) -> Optional[Role]:
        """
        Get user's highest level role.

        Args:
            user_id: User ID

        Returns:
            Role or None
        """
        from app.models.rbac.user_role import UserRole
        from sqlalchemy import desc

        stmt = select(Role).join(UserRole).where(
            UserRole.user_id == user_id
        ).order_by(desc(Role.level)).limit(1)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def assign_permission(
        self,
        role_id: UUID,
        permission_id: UUID
    ) -> RolePermission:
        """
        Assign permission to role.

        Args:
            role_id: Role ID
            permission_id: Permission ID

        Returns:
            Created RolePermission
        """
        # Check if already assigned
        existing = await self.find_one_or_fail(
            role_id=role_id,
            permission_id=permission_id
        )

        if existing:
            return existing

        role_permission = RolePermission(
            role_id=role_id,
            permission_id=permission_id
        )

        self.session.add(role_permission)
        await self.flush()

        return role_permission

    async def revoke_permission(
        self,
        role_id: UUID,
        permission_id: UUID
    ) -> bool:
        """
        Revoke permission from role.

        Args:
            role_id: Role ID
            permission_id: Permission ID

        Returns:
            True if revoked
        """
        stmt = select(RolePermission).where(
            and_(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id
            )
        )

        result = await self.session.execute(stmt)
        role_permission = result.scalar_one_or_none()

        if role_permission:
            await self.session.delete(role_permission)
            await self.flush()
            return True

        return False

    async def get_permissions(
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
        role = await self.get_with_permissions(role_id)
        if role:
            return list(role.permissions)
        return []

    async def bulk_assign_permissions(
        self,
        role_id: UUID,
        permission_ids: List[UUID]
    ) -> int:
        """
        Bulk assign permissions to role.

        Args:
            role_id: Role ID
            permission_ids: List of permission IDs

        Returns:
            Number of permissions assigned
        """
        count = 0
        for permission_id in permission_ids:
            await self.assign_permission(role_id, permission_id)
            count += 1
        return count

    async def bulk_revoke_permissions(
        self,
        role_id: UUID,
        permission_ids: List[UUID]
    ) -> int:
        """
        Bulk revoke permissions from role.

        Args:
            role_id: Role ID
            permission_ids: List of permission IDs

        Returns:
            Number of permissions revoked
        """
        count = 0
        for permission_id in permission_ids:
            if await self.revoke_permission(role_id, permission_id):
                count += 1
        return count


__all__ = ["RoleRepository"]
