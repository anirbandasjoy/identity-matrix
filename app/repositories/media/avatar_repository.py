"""
Avatar repository.
Handles avatar data access operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from pathlib import Path

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media.avatar import Avatar
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger
from app.config.settings import settings

logger = get_logger(__name__)


class AvatarRepository(GenericRepository[Avatar]):
    """Repository for Avatar model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Avatar)

    async def get_by_hash(
        self,
        file_hash: str
    ) -> Optional[Avatar]:
        """
        Get avatar by hash (for deduplication).

        Args:
            file_hash: SHA256 hash

        Returns:
            Avatar or None
        """
        return await self.find_one_or_fail(
            hash=file_hash,
            is_active=True
        )

    async def hash_exists(
        self,
        file_hash: str
    ) -> bool:
        """
        Check if hash exists.

        Args:
            file_hash: SHA256 hash

        Returns:
            True if hash exists
        """
        return await self.exists_where(
            hash=file_hash,
            is_active=True
        )

    async def get_user_avatars(
        self,
        user_id: UUID,
        include_deleted: bool = False
    ) -> List[Avatar]:
        """
        Get all avatars uploaded by a user.

        Args:
            user_id: User ID
            include_deleted: Include soft deleted avatars

        Returns:
            List of avatars
        """
        filters = {"uploaded_by": user_id}
        if not include_deleted:
            filters["is_active"] = True

        return await self.get_all(filters=filters)

    async def get_active_avatars(
        self,
        offset: int = 0,
        limit: int = 100
    ) -> List[Avatar]:
        """
        Get all active avatars.

        Args:
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of avatars
        """
        return await self.get_all(
            offset=offset,
            limit=limit,
            filters={"is_active": True}
        )

    async def get_by_format(
        self,
        format: str,
        offset: int = 0,
        limit: int = 100
    ) -> List[Avatar]:
        """
        Get avatars by format.

        Args:
            format: Image format (jpg, png, etc.)
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of avatars
        """
        return await self.get_all(
            offset=offset,
            limit=limit,
            filters={"format": format.lower(), "is_active": True}
        )

    async def soft_delete(
        self,
        avatar_id: UUID
    ) -> Optional[Avatar]:
        """
        Soft delete an avatar.

        Args:
            avatar_id: Avatar ID

        Returns:
            Deleted avatar or None
        """
        avatar = await self.get_by_id(avatar_id)
        if avatar:
            from app.utils.helpers import DateTimeHelper

            avatar.is_active = False
            avatar.deleted_at = DateTimeHelper.now_utc()
            await self.update(avatar)
        return avatar

    async def permanent_delete(
        self,
        avatar_id: UUID,
        delete_file: bool = True
    ) -> bool:
        """
        Permanently delete an avatar.

        Args:
            avatar_id: Avatar ID
            delete_file: Whether to delete the file from storage

        Returns:
            True if deleted
        """
        avatar = await self.get_by_id(avatar_id)
        if not avatar:
            return False

        # Delete file from storage
        if delete_file and avatar.storage_path:
            try:
                file_path = Path(avatar.storage_path)
                if file_path.exists():
                    file_path.unlink()
                    logger.info(f"Deleted avatar file: {avatar.storage_path}")
            except Exception as e:
                logger.error(f"Failed to delete avatar file: {e}")

        # Delete database record
        await self.delete(avatar)
        return True

    async def update_metadata(
        self,
        avatar_id: UUID,
        alt_text: Optional[str] = None,
        title: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> Optional[Avatar]:
        """
        Update avatar metadata.

        Args:
            avatar_id: Avatar ID
            alt_text: Alt text
            title: Title
            metadata: Additional metadata

        Returns:
            Updated avatar or None
        """
        updates = {}
        if alt_text is not None:
            updates["alt_text"] = alt_text
        if title is not None:
            updates["title"] = title
        if metadata is not None:
            existing = await self.get_by_id(avatar_id)
            if existing:
                existing_metadata = existing.metadata or {}
                existing_metadata.update(metadata)
                updates["metadata"] = existing_metadata

        return await self.update_by_id(avatar_id, **updates)

    async def get_storage_stats(
        self,
        user_id: Optional[UUID] = None
    ) -> dict:
        """
        Get storage statistics.

        Args:
            user_id: Optional user ID filter

        Returns:
            Storage stats
        """
        stmt = select(Avatar).where(Avatar.is_active == True)

        if user_id:
            stmt = stmt.where(Avatar.uploaded_by == user_id)

        result = await self.session.execute(stmt)
        avatars = result.scalars().all()

        total_size = sum(a.file_size for a in avatars)
        total_count = len(avatars)

        # Count by format
        from collections import Counter
        formats = Counter(a.format for a in avatars)

        return {
            "total_size": total_size,
            "total_size_mb": total_size / (1024 * 1024),
            "total_count": total_count,
            "formats": dict(formats)
        }

    async def cleanup_orphan_files(
        self
    ) -> int:
        """
        Clean up orphaned files (files without database records).

        Returns:
            Number of files cleaned up
        """
        # This is a simplified version - in production you'd want more robust checking
        upload_dir = Path(settings.AVATAR_UPLOAD_PATH)

        if not upload_dir.exists():
            return 0

        # Get all database file paths
        stmt = select(Avatar.storage_path).where(Avatar.is_active == True)
        result = await self.session.execute(stmt)
        db_paths = set(r[0] for r in result.all())

        # Check for orphaned files
        count = 0
        for file_path in upload_dir.rglob("*"):
            if file_path.is_file():
                relative_path = str(file_path.relative_to(upload_dir))
                if relative_path not in db_paths:
                    try:
                        file_path.unlink()
                        count += 1
                        logger.info(f"Deleted orphaned file: {relative_path}")
                    except Exception as e:
                        logger.error(f"Failed to delete orphaned file {relative_path}: {e}")

        return count

    async def restore(
        self,
        avatar_id: UUID
    ) -> Optional[Avatar]:
        """
        Restore a soft-deleted avatar.

        Args:
            avatar_id: Avatar ID

        Returns:
            Restored avatar or None
        """
        avatar = await self.get_by_id(avatar_id)
        if avatar and not avatar.is_active:
            avatar.is_active = True
            avatar.deleted_at = None
            await self.update(avatar)
        return avatar

    async def cleanup_deleted_avatars(
        self,
        days: int = 30
    ) -> int:
        """
        Permanently delete old soft-deleted avatars.

        Args:
            days: Days since deletion

        Returns:
            Number of avatars permanently deleted
        """
        cutoff = datetime.utcnow() - timedelta(days=days)

        stmt = select(Avatar).where(
            and_(
                Avatar.is_active == False,
                Avatar.deleted_at < cutoff
            )
        )

        result = await self.session.execute(stmt)
        avatars = result.scalars().all()

        count = 0
        for avatar in avatars:
            await self.permanent_delete(avatar.id, delete_file=True)
            count += 1

        return count


__all__ = ["AvatarRepository"]
