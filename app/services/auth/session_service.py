"""
Session service.
Handles session management operations.
"""

from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.user.session import Session
from app.repositories.user.session_repository import SessionRepository
from app.repositories.user.refresh_token_repository import RefreshTokenRepository
from app.repositories.user.device_repository import DeviceRepository
from app.utils.exceptions import NotFoundException
from app.config.logging_config import get_logger
from app.utils.helpers import DateTimeHelper

logger = get_logger(__name__)


class SessionService:
    """
    Service for session management.

    Handles:
    - Session creation
    - Session termination
    - Session activity tracking
    - Multi-device session management
    """

    def __init__(
        self,
        session_repo: SessionRepository,
        refresh_token_repo: RefreshTokenRepository,
        device_repo: DeviceRepository
    ):
        self.session_repo = session_repo
        self.refresh_token_repo = refresh_token_repo
        self.device_repo = device_repo

    async def create_session(
        self,
        user_id: UUID,
        device_id: Optional[UUID],
        refresh_token_id: Optional[UUID],
        ip_address: str,
        user_agent: str
    ) -> Session:
        """
        Create a new user session.

        Args:
            user_id: User ID
            device_id: Device ID (optional)
            refresh_token_id: Refresh token ID (optional)
            ip_address: IP address
            user_agent: User agent string

        Returns:
            Created session
        """
        session = Session(
            user_id=user_id,
            device_id=device_id,
            refresh_token_id=refresh_token_id,
            ip_address=ip_address,
            user_agent=user_agent,
            login_at=DateTimeHelper.now_utc(),
            is_active=True
        )

        created = await self.session_repo.create(session)

        logger.info(f"Created session {created.id} for user {user_id}")

        return created

    async def terminate_session(
        self,
        session_id: UUID
    ) -> Optional[Session]:
        """
        Terminate a specific session.

        Args:
            session_id: Session ID

        Returns:
            Terminated session or None

        Raises:
            NotFoundException: If session not found
        """
        session = await self.session_repo.terminate_session(session_id)

        if not session:
            raise NotFoundException(f"Session {session_id} not found")

        # Also revoke associated refresh token
        if session.refresh_token_id:
            await self.refresh_token_repo.revoke_token(session.refresh_token_id)

        logger.info(f"Terminated session {session_id}")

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
            except_session_id: Session ID to exclude (current session)

        Returns:
            Number of sessions terminated
        """
        sessions = await self.session_repo.get_active_sessions(user_id)

        count = 0
        for session in sessions:
            if except_session_id is None or session.id != except_session_id:
                await self.terminate_session(session.id)
                count += 1

        logger.info(f"Terminated {count} sessions for user {user_id}")

        return count

    async def terminate_other_sessions(
        self,
        user_id: UUID,
        current_session_id: UUID
    ) -> int:
        """
        Terminate all other sessions except current.

        Args:
            user_id: User ID
            current_session_id: Current session to keep

        Returns:
            Number of sessions terminated
        """
        return await self.terminate_all_user_sessions(user_id, current_session_id)

    async def terminate_device_sessions(
        self,
        user_id: UUID,
        device_id: UUID
    ) -> int:
        """
        Terminate all sessions for a specific device.

        Args:
            user_id: User ID
            device_id: Device ID

        Returns:
            Number of sessions terminated
        """
        sessions = await self.session_repo.get_by_device(device_id)

        count = 0
        for session in sessions:
            if session.user_id == user_id:
                await self.terminate_session(session.id)
                count += 1

        logger.info(f"Terminated {count} sessions for device {device_id}")

        return count

    async def update_activity(
        self,
        session_id: UUID
    ) -> Optional[Session]:
        """
        Update session last activity timestamp.

        Args:
            session_id: Session ID

        Returns:
            Updated session or None
        """
        session = await self.session_repo.update_activity(session_id)

        if session:
            # Also update device last seen
            if session.device_id:
                await self.device_repo.update_last_seen(session.device_id)

        return session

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
        return await self.session_repo.get_active_sessions(user_id)

    async def get_session_count(
        self,
        user_id: UUID
    ) -> int:
        """
        Get number of active sessions for a user.

        Args:
            user_id: User ID

        Returns:
            Number of active sessions
        """
        return await self.session_repo.get_active_session_count(user_id)

    async def is_session_valid(
        self,
        session_id: UUID
    ) -> bool:
        """
        Check if a session is valid (active and not expired).

        Args:
            session_id: Session ID

        Returns:
            True if valid
        """
        return await self.session_repo.is_session_valid(session_id)

    async def cleanup_expired_sessions(
        self,
        expiry_minutes: Optional[int] = None
    ) -> int:
        """
        Clean up expired sessions.

        Args:
            expiry_minutes: Custom expiry period

        Returns:
            Number of sessions cleaned up
        """
        return await self.session_repo.cleanup_expired_sessions(expiry_minutes)

    async def get_current_session_info(
        self,
        session_id: UUID
    ) -> Optional[dict]:
        """
        Get detailed information about a session.

        Args:
            session_id: Session ID

        Returns:
            Session info dict or None
        """
        session = await self.session_repo.get_by_id(session_id)

        if not session:
            return None

        # Get device info if available
        device = None
        if session.device_id:
            device = await self.device_repo.get_by_id(session.device_id)

        return {
            "session_id": str(session.id),
            "user_id": str(session.user_id),
            "login_at": session.login_at.isoformat(),
            "last_activity_at": session.last_activity_at.isoformat() if session.last_activity_at else None,
            "ip_address": session.ip_address,
            "is_active": session.is_active,
            "device": {
                "id": str(device.id),
                "name": device.device_name,
                "type": device.device_type,
                "is_trusted": device.is_trusted
            } if device else None
        }

    async def validate_session_and_token(
        self,
        user_id: UUID,
        session_id: UUID,
        refresh_token_id: UUID
    ) -> bool:
        """
        Validate that session and refresh token match and are valid.

        Args:
            user_id: User ID
            session_id: Session ID
            refresh_token_id: Refresh token ID

        Returns:
            True if valid
        """
        # Get session
        session = await self.session_repo.get_by_id(session_id)

        if not session or not session.is_active:
            return False

        # Check user matches
        if session.user_id != user_id:
            return False

        # Check refresh token matches
        if session.refresh_token_id != refresh_token_id:
            return False

        # Check refresh token is valid
        refresh_token = await self.refresh_token_repo.get_by_id(refresh_token_id)

        if not refresh_token or refresh_token.is_revoked:
            return False

        # Check expiration
        if refresh_token.expires_at and refresh_token.expires_at < datetime.utcnow():
            return False

        return True


__all__ = ["SessionService"]
