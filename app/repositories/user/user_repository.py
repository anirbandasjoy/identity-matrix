"""
User repository - User data access layer.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.base import GenericRepository
from app.models.user import User
from app.config.constants import UserStatus


class UserRepository(GenericRepository[User]):
    """Repository for User model operations."""

    def __init__(self, session: AsyncSession):
        """
        Initialize user repository.

        Args:
            session: Database session
        """
        super().__init__(session, User)

    # ========== Status Management ==========

    async def get_by_status(
        self,
        status: UserStatus,
        offset: int = 0,
        limit: int = 100
    ) -> List[User]:
        """
        Get users by status.

        Args:
            status: User status to filter by
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of users with specified status
        """
        return await self.get_all(
            offset=offset,
            limit=limit,
            filters={"status": status.value}
        )

    async def get_active_users(
        self,
        offset: int = 0,
        limit: int = 100
    ) -> List[User]:
        """Get all active users."""
        return await self.get_by_status(UserStatus.ACTIVE, offset, limit)

    async def get_suspended_users(
        self,
        offset: int = 0,
        limit: int = 100
    ) -> List[User]:
        """Get all suspended users."""
        return await self.get_by_status(UserStatus.SUSPENDED, offset, limit)

    # ========== Soft Delete ==========

    async def soft_delete(
        self,
        user_id: UUID,
        deleted_by: UUID
    ) -> Optional[User]:
        """
        Soft delete a user.

        Args:
            user_id: User ID to delete
            deleted_by: User who is performing the deletion

        Returns:
            Updated user or None
        """
        user = await self.get_by_id(user_id)
        if user:
            from app.utils.helpers import DateTimeHelper
            user.status = UserStatus.SOFT_DELETED
            user.deleted_at = DateTimeHelper.now_utc()
            user.deleted_by = deleted_by
            await self.update(user)
            return user
        return None

    async def recover(
        self,
        user_id: UUID
    ) -> Optional[User]:
        """
        Recover a soft deleted user.

        Args:
            user_id: User ID to recover

        Returns:
            Recovered user or None
        """
        user = await self.get_by_id(user_id)
        if user and user.deleted_at:
            user.status = UserStatus.ACTIVE
            user.deleted_at = None
            user.deleted_by = None
            await self.update(user)
            return user
        return None

    async def get_deleted_users(
        self,
        offset: int = 0,
        limit: int = 100
    ) -> List[User]:
        """
        Get all soft deleted users.

        Args:
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of deleted users
        """
        stmt = select(User).where(User.deleted_at.isnot(None))
        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # ========== Status Changes ==========

    async def suspend(
        self,
        user_id: UUID
    ) -> Optional[User]:
        """
        Suspend a user.

        Args:
            user_id: User ID to suspend

        Returns:
            Suspended user or None
        """
        user = await self.get_by_id(user_id)
        if user:
            user.suspend()
            await self.update(user)
            return user
        return None

    async def activate(
        self,
        user_id: UUID
    ) -> Optional[User]:
        """
        Activate a suspended user.

        Args:
            user_id: User ID to activate

        Returns:
            Activated user or None
        """
        user = await self.get_by_id(user_id)
        if user:
            user.activate()
            await self.update(user)
            return user
        return None

    async def terminate(
        self,
        user_id: UUID
    ) -> Optional[User]:
        """
        Terminate a user (final state).

        Args:
            user_id: User ID to terminate

        Returns:
            Terminated user or None
        """
        user = await self.get_by_id(user_id)
        if user:
            user.terminate()
            await self.update(user)
            return user
        return None

    # ========== Bulk Operations ==========

    async def bulk_suspend(
        self,
        user_ids: List[UUID]
    ) -> int:
        """
        Bulk suspend users.

        Args:
            user_ids: List of user IDs to suspend

        Returns:
            Number of users suspended
        """
        users = []
        for user_id in user_ids:
            user = await self.get_by_id(user_id)
            if user:
                user.suspend()
                users.append(user)

        if users:
            await self.bulk_update(users)
        return len(users)

    async def bulk_activate(
        self,
        user_ids: List[UUID]
    ) -> int:
        """
        Bulk activate users.

        Args:
            user_ids: List of user IDs to activate

        Returns:
            Number of users activated
        """
        users = []
        for user_id in user_ids:
            user = await self.get_by_id(user_id)
            if user:
                user.activate()
                users.append(user)

        if users:
            await self.bulk_update(users)
        return len(users)

    # ========== Statistics ==========

    async def count_by_status(
        self,
        status: UserStatus
    ) -> int:
        """
        Count users by status.

        Args:
            status: User status

        Returns:
            Count of users with status
        """
        return await self.count(filters={"status": status.value})

    async def get_statistics(self) -> dict:
        """
        Get user statistics.

        Returns:
            Dictionary with user counts by status
        """
        return {
            "total": await self.count(),
            "active": await self.count_by_status(UserStatus.ACTIVE),
            "suspended": await self.count_by_status(UserStatus.SUSPENDED),
            "soft_deleted": await self.count_by_status(UserStatus.SOFT_DELETED),
            "terminated": await self.count_by_status(UserStatus.TERMINATED),
        }
