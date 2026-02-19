"""
Session repository.
Handles session data access operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.session import Session
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger
from app.config.settings import settings

logger = get_logger(__name__)


class SessionRepository(GenericRepository[Session]):
    """Repository for Session model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Session)

    async def get_active_sessions(
        self,
        user_id: UUID
    ) -> List[Session]:
        """
        Get all active sessions for a user.

        Args:
            user_id: User ID

        Returns:
            List of active sessions
        """
        return await self.find(user_id=user_id, is_active=True)

    async def get_by_device(
        self,
        device_id: UUID
    ) -> List[Session]:
        """
        Get all sessions for a device.

        Args:
            device_id: Device ID

        Returns:
            List of sessions
        """
        return await self.find(device_id=device_id)

    async def get_by_refresh_token(
        self,
        refresh_token_id: UUID
    ) -> Optional[Session]:
        """
        Get session by refresh token ID.

        Args:
            refresh_token_id: Refresh token ID

        Returns:
            Session or None
        """
        return await self.find_one(refresh_token_id=refresh_token_id)

    async def terminate_session(
        self,
        session_id: UUID
    ) -> Optional[Session]:
        """
        Terminate a session.

        Args:
            session_id: Session ID

        Returns:
            Terminated session or None
        """
        from app.utils.helpers import DateTimeHelper

        session = await self.get_by_id(session_id)
        if session:
            session.is_active = False
            session.logout_at = DateTimeHelper.now_utc()
            await self.update(session)
        return session

    async def terminate_all_user_sessions(
        self,
        user_id: UUID,
        except_session_id: Optional[UUID] = None
    ) -> int:
        """
        Terminate all sessions for a user.

        Args:
            user_id: User ID
            except_session_id: Session ID to exclude

        Returns:
            Number of sessions terminated
        """
        sessions = await self.get_active_sessions(user_id)

        count = 0
        for session in sessions:
            if except_session_id is None or session.id != except_session_id:
                await self.terminate_session(session.id)
                count += 1

        return count

    async def update_activity(
        self,
        session_id: UUID
    ) -> Optional[Session]:
        """
        Update session last activity.

        Args:
            session_id: Session ID

        Returns:
            Updated session or None
        """
        return await self.update_by_id(
            session_id,
            last_activity_at=datetime.utcnow()
        )

    async def cleanup_expired_sessions(
        self,
        expiry_minutes: Optional[int] = None
    ) -> int:
        """
        Clean up expired sessions.

        Args:
            expiry_minutes: Expiry period in minutes

        Returns:
            Number of sessions cleaned up
        """
        if expiry_minutes is None:
            expiry_minutes = settings.SESSION_EXPIRE_MINUTES

        cutoff = datetime.utcnow() - timedelta(minutes=expiry_minutes)

        stmt = select(Session).where(
            and_(
                Session.is_active == True,
                Session.last_activity_at < cutoff
            )
        )

        result = await self.session.execute(stmt)
        sessions = result.scalars().all()

        count = 0
        for session in sessions:
            session.is_active = False
            await self.update(session)
            count += 1

        return count

    async def get_active_session_count(
        self,
        user_id: UUID
    ) -> int:
        """
        Count active sessions for a user.

        Args:
            user_id: User ID

        Returns:
            Number of active sessions
        """
        return await self.count(filters={"user_id": user_id, "is_active": True})

    async def is_session_valid(
        self,
        session_id: UUID
    ) -> bool:
        """
        Check if session is valid (active and not expired).

        Args:
            session_id: Session ID

        Returns:
            True if valid
        """
        session = await self.get_by_id(session_id)
        if not session or not session.is_active:
            return False

        if session.last_activity_at:
            expiry = datetime.utcnow() - timedelta(minutes=settings.SESSION_EXPIRE_MINUTES)
            return session.last_activity_at > expiry

        return True


__all__ = ["SessionRepository"]
