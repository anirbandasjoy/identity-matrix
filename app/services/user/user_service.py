"""
User service.
Handles user management operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.user import User
from app.config.constants import UserStatus
from app.repositories.user.user_repository import UserRepository
from app.repositories.user.identity_repository import IdentityRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.exceptions import (
    NotFoundException,
    ConflictException,
    ValidationException
)
from app.config.logging_config import get_logger
from app.utils.helpers import DateTimeHelper

logger = get_logger(__name__)


class UserService:
    """
    Service for user management.

    Handles:
    - User status management
    - User lifecycle operations
    - User queries
    """

    def __init__(
        self,
        user_repo: UserRepository,
        identity_repo: IdentityRepository,
        profile_repo: ProfileRepository,
        activity_repo: ActivityRepository
    ):
        self.user_repo = user_repo
        self.identity_repo = identity_repo
        self.profile_repo = profile_repo
        self.activity_repo = activity_repo

    async def get_user(
        self,
        user_id: UUID,
        include_deleted: bool = False
    ) -> User:
        """
        Get user by ID.

        Args:
            user_id: User ID
            include_deleted: Include soft-deleted users

        Returns:
            User

        Raises:
            NotFoundException: If user not found
        """
        user = await self.user_repo.get_by_id(user_id)

        if not user or (not include_deleted and user.is_deleted):
            raise NotFoundException(f"User {user_id} not found")

        return user

    async def get_user_with_details(
        self,
        user_id: UUID
    ) -> dict:
        """
        Get user with profile and identities.

        Args:
            user_id: User ID

        Returns:
            User details dict

        Raises:
            NotFoundException: If user not found
        """
        user = await self.get_user(user_id)

        profile = await self.profile_repo.get_by_user_id(user_id)
        identities = await self.identity_repo.get_user_identities(user_id)

        return {
            "user": user,
            "profile": profile,
            "identities": identities
        }

    async def list_users(
        self,
        offset: int = 0,
        limit: int = 50,
        status: Optional[UserStatus] = None,
        search: Optional[str] = None
    ) -> tuple[List[User], int]:
        """
        List users with filters.

        Args:
            offset: Pagination offset
            limit: Pagination limit
            status: Filter by status
            search: Search term

        Returns:
            Tuple of (users, total)
        """
        filters = {}
        if status:
            filters["status"] = status

        if search:
            # Search by email identities
            from sqlalchemy import select, or_
            from app.models.user.identity import Identity

            stmt = select(User).join(Identity).where(
                or_(
                    Identity.identifier.ilike(f"%{search}%"),
                    User.id == UUID(search) if self._is_valid_uuid(search) else False
                )
            )

            if status:
                stmt = stmt.where(User.status == status)

            # Get total count
            from sqlalchemy import func
            count_stmt = select(func.count(User.id)).join(Identity).where(
                or_(
                    Identity.identifier.ilike(f"%{search}%"),
                    User.id == UUID(search) if self._is_valid_uuid(search) else False
                )
            )

            if status:
                count_stmt = count_stmt.where(User.status == status)

            count_result = await self.user_repo.session.execute(count_stmt)
            total = count_result.scalar() or 0

            # Get paginated results
            stmt = stmt.offset(offset).limit(limit)
            result = await self.user_repo.session.execute(stmt)
            users = list(result.scalars().all())

            return users, total

        # Get without search
        total = await self.user_repo.count(filters=filters)
        users = await self.user_repo.get_all(
            offset=offset,
            limit=limit,
            filters=filters
        )

        return users, total

    async def update_status(
        self,
        user_id: UUID,
        new_status: UserStatus,
        updated_by: UUID
    ) -> User:
        """
        Update user status.

        Args:
            user_id: User ID
            new_status: New status
            updated_by: Admin user ID

        Returns:
            Updated user

        Raises:
            NotFoundException: If user not found
        """
        user = await self.get_user(user_id, include_deleted=True)

        user.status = new_status
        user = await self.user_repo.update(user)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=updated_by,
            action=f"admin.user.{new_status.value}",
            resource_type="user",
            resource_id=user_id
        )

        logger.info(f"User {user_id} status updated to {new_status.value} by {updated_by}")

        return user

    async def suspend_user(
        self,
        user_id: UUID,
        suspended_by: UUID
    ) -> User:
        """
        Suspend a user.

        Args:
            user_id: User ID
            suspended_by: Admin user ID

        Returns:
            Suspended user
        """
        return await self.update_status(user_id, UserStatus.SUSPENDED, suspended_by)

    async def activate_user(
        self,
        user_id: UUID,
        activated_by: UUID
    ) -> User:
        """
        Activate a suspended user.

        Args:
            user_id: User ID
            activated_by: Admin user ID

        Returns:
            Activated user
        """
        return await self.update_status(user_id, UserStatus.ACTIVE, activated_by)

    async def soft_delete_user(
        self,
        user_id: UUID,
        deleted_by: UUID
    ) -> User:
        """
        Soft delete a user.

        Args:
            user_id: User ID
            deleted_by: Admin user ID

        Returns:
            Soft-deleted user
        """
        user = await self.get_user(user_id, include_deleted=True)

        user = await self.user_repo.soft_delete(user_id, deleted_by)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=deleted_by,
            action="admin.user.soft_delete",
            resource_type="user",
            resource_id=user_id
        )

        logger.info(f"User {user_id} soft deleted by {deleted_by}")

        return user

    async def recover_user(
        self,
        user_id: UUID,
        recovered_by: UUID
    ) -> User:
        """
        Recover a soft-deleted user.

        Args:
            user_id: User ID
            recovered_by: Admin user ID

        Returns:
            Recovered user

        Raises:
            NotFoundException: If user not found
            ValidationException: If user is not soft deleted
        """
        user = await self.get_user(user_id, include_deleted=True)

        if not user.is_deleted:
            raise ValidationException("User is not soft deleted")

        user.status = UserStatus.ACTIVE
        user.deleted_at = None
        user.deleted_by = None

        user = await self.user_repo.update(user)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=recovered_by,
            action="admin.user.recover",
            resource_type="user",
            resource_id=user_id
        )

        logger.info(f"User {user_id} recovered by {recovered_by}")

        return user

    async def terminate_user(
        self,
        user_id: UUID,
        terminated_by: UUID
    ) -> bool:
        """
        Permanently terminate (hard delete) a user.

        Args:
            user_id: User ID
            terminated_by: Admin user ID

        Returns:
            True if terminated

        Raises:
            NotFoundException: If user not found
            ValidationException: If user is active
        """
        user = await self.get_user(user_id, include_deleted=True)

        if user.status == UserStatus.ACTIVE:
            raise ValidationException("Cannot terminate active user")

        # Hard delete user (cascade will delete related records)
        await self.user_repo.delete(user)

        # Log activity before deletion
        await self.activity_repo.log_activity(
            user_id=terminated_by,
            action="admin.user.terminate",
            resource_type="user",
            resource_id=user_id
        )

        logger.warning(f"User {user_id} permanently terminated by {terminated_by}")

        return True

    async def get_deleted_users(
        self,
        offset: int = 0,
        limit: int = 50
    ) -> tuple[List[User], int]:
        """
        List soft-deleted users.

        Args:
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            Tuple of (users, total)
        """
        filters = {"status": UserStatus.SOFT_DELETED}
        total = await self.user_repo.count(filters=filters)
        users = await self.user_repo.get_all(
            offset=offset,
            limit=limit,
            filters=filters
        )

        return users, total

    async def count_users(
        self,
        status: Optional[UserStatus] = None
    ) -> int:
        """
        Count users.

        Args:
            status: Optional status filter

        Returns:
            User count
        """
        filters = {"status": status} if status else {}
        return await self.user_repo.count(filters=filters)

    def _is_valid_uuid(self, value: str) -> bool:
        """Check if value is valid UUID."""
        try:
            UUID(value)
            return True
        except ValueError:
            return False


__all__ = ["UserService"]
