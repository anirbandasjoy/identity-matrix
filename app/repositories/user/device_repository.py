"""
Device repository.
Handles device data access operations.
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.device import Device
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class DeviceRepository(GenericRepository[Device]):
    """Repository for Device model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Device)

    async def get_user_devices(
        self,
        user_id: UUID,
        include_revoked: bool = False
    ) -> List[Device]:
        """
        Get all devices for a user.

        Args:
            user_id: User ID
            include_revoked: Include revoked devices

        Returns:
            List of devices
        """
        filters = {"user_id": user_id}
        return await self.get_all(filters=filters)

    async def get_trusted_devices(
        self,
        user_id: UUID
    ) -> List[Device]:
        """
        Get trusted devices for a user.

        Args:
            user_id: User ID

        Returns:
            List of trusted devices
        """
        return await self.find(user_id=user_id, is_trusted=True)

    async def get_by_fingerprint(
        self,
        user_id: UUID,
        fingerprint_fields: dict
    ) -> Optional[Device]:
        """
        Get device by fingerprint fields.

        Args:
            user_id: User ID
            fingerprint_fields: Dict of fingerprint fields

        Returns:
            Device or None
        """
        stmt = select(Device).where(Device.user_id == user_id)

        for key, value in fingerprint_fields.items():
            if hasattr(Device, key) and value is not None:
                stmt = stmt.where(getattr(Device, key) == value)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def mark_trusted(
        self,
        device_id: UUID,
        trusted: bool = True
    ) -> Optional[Device]:
        """
        Mark device as trusted/untrusted.

        Args:
            device_id: Device ID
            trusted: Trust status

        Returns:
            Updated device or None
        """
        return await self.update_by_id(device_id, is_trusted=trusted)

    async def update_last_seen(
        self,
        device_id: UUID
    ) -> Optional[Device]:
        """
        Update device last seen timestamp.

        Args:
            device_id: Device ID

        Returns:
            Updated device or None
        """
        return await self.update_by_id(device_id, last_seen_at=datetime.utcnow())

    async def revoke_device(
        self,
        device_id: UUID
    ) -> bool:
        """
        Revoke a device (delete).

        Args:
            device_id: Device ID

        Returns:
            True if revoked
        """
        return await self.delete_by_id(device_id)

    async def revoke_all_user_devices(
        self,
        user_id: UUID,
        except_device_id: Optional[UUID] = None
    ) -> int:
        """
        Revoke all devices for a user.

        Args:
            user_id: User ID
            except_device_id: Device ID to exclude

        Returns:
            Number of devices revoked
        """
        devices = await self.get_user_devices(user_id)

        count = 0
        for device in devices:
            if except_device_id is None or device.id != except_device_id:
                await self.delete(device)
                count += 1

        return count

    async def get_stale_devices(
        self,
        days: int = 90
    ) -> List[Device]:
        """
        Get devices not seen in specified days.

        Args:
            days: Number of days

        Returns:
            List of stale devices
        """
        cutoff = datetime.utcnow() - timedelta(days=days)

        stmt = select(Device).where(Device.last_seen_at < cutoff)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_user_devices(
        self,
        user_id: UUID
    ) -> int:
        """
        Count devices for a user.

        Args:
            user_id: User ID

        Returns:
            Number of devices
        """
        return await self.count(filters={"user_id": user_id})

    async def count_trusted_devices(
        self,
        user_id: UUID
    ) -> int:
        """
        Count trusted devices for a user.

        Args:
            user_id: User ID

        Returns:
            Number of trusted devices
        """
        return await self.count(filters={"user_id": user_id, "is_trusted": True})


__all__ = ["DeviceRepository"]
