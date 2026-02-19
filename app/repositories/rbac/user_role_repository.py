"""
User Role repository.
Handles user role assignment operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.rbac.user_role import UserRole
from app.models.rbac.role import Role
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class UserRoleRepository(GenericRepository[UserRole]):
    """Repository for UserRole model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, UserRole)

    async def get_user_roles(
        self,
        user_id: UUID,
        include_expired: bool = False
    ) -> List[UserRole]:
        """
        Get all roles for a user.

        Args:
            user_id: User ID
            include_expired: Include expired role assignments

        Returns:
            List of user roles
        """
        stmt = select(UserRole).where(UserRole.user_id == user_id)

        if not include_expired:
            stmt = stmt.where(
                or_(
                    UserRole.expires_at == None,
                    UserRole.expires_at > datetime.utcnow()
                )
            )

        stmt = stmt.options(selectinload(UserRole.role))

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_role_slugs(
        self,
        user_id: UUID
    ) -> List[str]:
        """
        Get user role slugs.

        Args:
            user_id: User ID

        Returns:
            List of role slugs
        """
        user_roles = await self.get_user_roles(user_id)
        return [ur.role.slug for ur in user_roles if ur.role]

    async def get_role_users(
        self,
        role_id: UUID,
        include_expired: bool = False
    ) -> List[UserRole]:
        """
        Get all users with a role.

        Args:
            role_id: Role ID
            include_expired: Include expired assignments

        Returns:
            List of user roles
        """
        stmt = select(UserRole).where(UserRole.role_id == role_id)

        if not include_expired:
            stmt = stmt.where(
                or_(
                    UserRole.expires_at == None,
                    UserRole.expires_at > datetime.utcnow()
                )
            )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def assign_role(
        self,
        user_id: UUID,
        role_id: UUID,
        granted_by: Optional[UUID] = None,
        expires_at: Optional[datetime] = None
    ) -> UserRole:
        """
        Assign role to user.

        Args:
            user_id: User ID
            role_id: Role ID
            granted_by: Admin user ID who granted
            expires_at: Optional expiration

        Returns:
            Created UserRole
        """
        # Check if already assigned
        existing = await self.find_one(
            user_id=user_id,
            role_id=role_id
        )

        if existing:
            # Update existing assignment
            if granted_by:
                existing.granted_by = granted_by
            if expires_at:
                existing.expires_at = expires_at
            await self.update(existing)
            return existing

        user_role = UserRole(
            user_id=user_id,
            role_id=role_id,
            granted_by=granted_by,
            expires_at=expires_at
        )

        return await self.create(user_role)

    async def revoke_role(
        self,
        user_id: UUID,
        role_id: UUID
    ) -> bool:
        """
        Revoke role from user.

        Args:
            user_id: User ID
            role_id: Role ID

        Returns:
            True if revoked
        """
        user_role = await self.find_one(
            user_id=user_id,
            role_id=role_id
        )

        if user_role:
            await self.delete(user_role)
            return True

        return False

    async def revoke_all_user_roles(
        self,
        user_id: UUID
    ) -> int:
        """
        Revoke all roles from user.

        Args:
            user_id: User ID

        Returns:
            Number of roles revoked
        """
        user_roles = await self.get_user_roles(user_id)

        count = 0
        for user_role in user_roles:
            await self.delete(user_role)
            count += 1

        return count

    async def has_role(
        self,
        user_id: UUID,
        role_slug: str
    ) -> bool:
        """
        Check if user has role.

        Args:
            user_id: User ID
            role_slug: Role slug

        Returns:
            True if user has role
        """
        stmt = select(UserRole).join(Role).where(
            and_(
                UserRole.user_id == user_id,
                Role.slug == role_slug,
                or_(
                    UserRole.expires_at == None,
                    UserRole.expires_at > datetime.utcnow()
                )
            )
        ).limit(1)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def has_role_id(
        self,
        user_id: UUID,
        role_id: UUID
    ) -> bool:
        """
        Check if user has role by ID.

        Args:
            user_id: User ID
            role_id: Role ID

        Returns:
            True if user has role
        """
        return await self.exists_where(
            user_id=user_id,
            role_id=role_id
        )

    async def cleanup_expired_assignments(
        self
    ) -> int:
        """
        Clean up expired role assignments.

        Returns:
            Number of assignments cleaned up
        """
        stmt = select(UserRole).where(
            and_(
                UserRole.expires_at != None,
                UserRole.expires_at < datetime.utcnow()
            )
        )

        result = await self.session.execute(stmt)
        user_roles = result.scalars().all()

        count = 0
        for user_role in user_roles:
            await self.delete(user_role)
            count += 1

        return count

    async def count_role_users(
        self,
        role_id: UUID,
        active_only: bool = True
    ) -> int:
        """
        Count users with a role.

        Args:
            role_id: Role ID
            active_only: Count only active (non-expired) assignments

        Returns:
            Number of users
        """
        stmt = select(UserRole).where(UserRole.role_id == role_id)

        if active_only:
            stmt = stmt.where(
                or_(
                    UserRole.expires_at == None,
                    UserRole.expires_at > datetime.utcnow()
                )
            )

        result = await self.session.execute(stmt)
        return len(result.all())


__all__ = ["UserRoleRepository"]
