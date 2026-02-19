"""
Activity repository.
Handles activity logging data access operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity.activity import Activity
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class ActivityRepository(GenericRepository[Activity]):
    """Repository for Activity model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Activity)

    async def log_activity(
        self,
        user_id: Optional[UUID],
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        metadata: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        severity: str = "info"
    ) -> Activity:
        """
        Log an activity.

        Args:
            user_id: User ID (None for system activities)
            action: Action performed
            resource_type: Resource type
            resource_id: Resource ID
            metadata: Additional metadata
            ip_address: IP address
            user_agent: User agent
            severity: Severity level

        Returns:
            Created activity
        """
        activity = Activity(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata or {},
            ip_address=ip_address,
            user_agent=user_agent,
            severity=severity
        )

        return await self.create(activity)

    async def get_user_activities(
        self,
        user_id: UUID,
        offset: int = 0,
        limit: int = 50,
        action: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> List[Activity]:
        """
        Get activities for a user.

        Args:
            user_id: User ID
            offset: Pagination offset
            limit: Pagination limit
            action: Filter by action
            date_from: Start date
            date_to: End date

        Returns:
            List of activities
        """
        stmt = select(Activity).where(Activity.user_id == user_id)

        if action:
            stmt = stmt.where(Activity.action == action)

        if date_from:
            stmt = stmt.where(Activity.created_at >= date_from)

        if date_to:
            stmt = stmt.where(Activity.created_at <= date_to)

        stmt = stmt.order_by(Activity.created_at.desc())
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_resource_activities(
        self,
        resource_type: str,
        resource_id: UUID,
        offset: int = 0,
        limit: int = 50
    ) -> List[Activity]:
        """
        Get activities for a resource.

        Args:
            resource_type: Resource type
            resource_id: Resource ID
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of activities
        """
        return await self.get_all(
            offset=offset,
            limit=limit,
            filters={
                "resource_type": resource_type,
                "resource_id": resource_id
            }
        )

    async def get_security_events(
        self,
        offset: int = 0,
        limit: int = 100,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        severity: Optional[str] = None
    ) -> List[Activity]:
        """
        Get security-related activities.

        Args:
            offset: Pagination offset
            limit: Pagination limit
            date_from: Start date
            date_to: End date
            severity: Severity filter

        Returns:
            List of security activities
        """
        from app.schemas.activity.activity_schema import ActivityAction

        security_actions = [
            ActivityAction.LOGIN_FAILED,
            ActivityAction.SUSPICIOUS_ACTIVITY,
            ActivityAction.RATE_LIMIT_EXCEEDED,
            ActivityAction.UNAUTHORIZED_ACCESS
        ]

        stmt = select(Activity).where(Activity.action.in_(security_actions))

        if date_from:
            stmt = stmt.where(Activity.created_at >= date_from)

        if date_to:
            stmt = stmt.where(Activity.created_at <= date_to)

        if severity:
            stmt = stmt.where(Activity.severity == severity)

        stmt = stmt.order_by(Activity.created_at.desc())
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_activity_summary(
        self,
        user_id: UUID,
        days: int = 30
    ) -> dict:
        """
        Get activity summary for a user.

        Args:
            user_id: User ID
            days: Number of days to look back

        Returns:
            Activity summary
        """
        from app.schemas.activity.activity_schema import ActivityAction

        cutoff = datetime.utcnow() - timedelta(days=days)

        activities = await self.get_user_activities(
            user_id=user_id,
            date_from=cutoff,
            limit=10000
        )

        login_count = sum(1 for a in activities if a.action == ActivityAction.LOGIN)
        failed_login_count = sum(1 for a in activities if a.action == ActivityAction.LOGIN_FAILED)

        last_activity = activities[0].created_at if activities else None
        last_login = None
        last_ip = None

        for activity in activities:
            if activity.action == ActivityAction.LOGIN and last_login is None:
                last_login = activity.created_at
                last_ip = activity.ip_address
                break

        return {
            "user_id": user_id,
            "total_activities": len(activities),
            "login_count": login_count,
            "failed_login_count": failed_login_count,
            "last_activity": last_activity,
            "last_login": last_login,
            "last_ip": last_ip
        }

    async def get_security_audit(
        self,
        date_from: datetime,
        date_to: datetime
    ) -> dict:
        """
        Get security audit report.

        Args:
            date_from: Start date
            date_to: End date

        Returns:
            Security audit data
        """
        from app.schemas.activity.activity_schema import ActivityAction

        stmt = select(Activity).where(
            and_(
                Activity.created_at >= date_from,
                Activity.created_at <= date_to
            )
        )

        result = await self.session.execute(stmt)
        activities = result.scalars().all()

        failed_logins = sum(1 for a in activities if a.action == ActivityAction.LOGIN_FAILED)
        suspicious = sum(1 for a in activities if a.action == ActivityAction.SUSPICIOUS_ACTIVITY)
        unauthorized = sum(1 for a in activities if a.action == ActivityAction.UNAUTHORIZED_ACCESS)

        # Get unique IPs
        ips = set(a.ip_address for a in activities if a.ip_address)

        # Get top users
        from collections import Counter
        user_actions = [a.user_id for a in activities if a.user_id]
        top_users = Counter(user_actions).most_common(10)

        # Get top IPs
        ip_actions = [a.ip_address for a in activities if a.ip_address]
        top_ips = Counter(ip_actions).most_common(10)

        return {
            "period_start": date_from,
            "period_end": date_to,
            "total_events": len(activities),
            "failed_logins": failed_logins,
            "suspicious_activities": suspicious,
            "unauthorized_access": unauthorized,
            "unique_ips": len(ips),
            "top_ips": [{"ip": ip, "count": count} for ip, count in top_ips],
            "top_users": [{"user_id": str(uid), "count": count} for uid, count in top_users]
        }

    async def cleanup_old_activities(
        self,
        days: int = 90
    ) -> int:
        """
        Clean up old activities.

        Args:
            days: Days to keep

        Returns:
            Number of activities deleted
        """
        cutoff = datetime.utcnow() - timedelta(days=days)

        stmt = select(Activity).where(Activity.created_at < cutoff)

        result = await self.session.execute(stmt)
        activities = result.scalars().all()

        count = 0
        for activity in activities:
            await self.delete(activity)
            count += 1

        return count

    async def get_failed_login_count(
        self,
        user_id: Optional[UUID] = None,
        ip_address: Optional[str] = None,
        minutes: int = 15
    ) -> int:
        """
        Count failed logins in time window.

        Args:
            user_id: Optional user ID
            ip_address: Optional IP address
            minutes: Time window in minutes

        Returns:
            Failed login count
        """
        from app.schemas.activity.activity_schema import ActivityAction

        cutoff = datetime.utcnow() - timedelta(minutes=minutes)

        stmt = select(Activity).where(
            and_(
                Activity.action == ActivityAction.LOGIN_FAILED,
                Activity.created_at >= cutoff
            )
        )

        if user_id:
            stmt = stmt.where(Activity.user_id == user_id)

        if ip_address:
            stmt = stmt.where(Activity.ip_address == ip_address)

        result = await self.session.execute(stmt)
        return len(result.all())


__all__ = ["ActivityRepository"]
