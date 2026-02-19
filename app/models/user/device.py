"""
Device model - Tracks user devices for security.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import ENUM as PGEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.config.constants import DeviceType

# Create PostgreSQL ENUM for device type
device_type_enum = PGEnum(
    DeviceType,
    name="device_type",
    create_type=True
)


class Device(Base):
    """
    Device model - User device tracking.

    Tracks all devices used by a user for security purposes.
    Helps detect suspicious logins from unknown devices.

    Attributes:
        id: Unique identifier
        user_id: Reference to User
        device_name: Human-readable device name
        device_type: Type of device (desktop, mobile, tablet)
        device_brand: Device brand (e.g., Apple, Samsung)
        device_model: Device model (e.g., iPhone 13, Galaxy S21)
        os_name: Operating system name (e.g., iOS, Android, Windows)
        os_version: OS version
        browser_name: Browser name (e.g., Chrome, Safari)
        browser_version: Browser version
        ip_address: IP address used by device
        user_agent: Full user agent string
        is_trusted: Whether device is marked as trusted
        last_used_at: Last time this device was used
        created_at: Device registration timestamp
        updated_at: Last update timestamp
    """

    # Foreign key to User
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Device identification
    device_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    device_type: Mapped[DeviceType] = mapped_column(
        device_type_enum,
        nullable=False,
        index=True
    )
    device_brand: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    device_model: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )

    # OS and Browser
    os_name: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    os_version: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    browser_name: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    browser_version: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )

    # Network info
    ip_address: Mapped[str] = mapped_column(
        String(45),  # IPv6 can be up to 45 chars
        nullable=False
    )
    user_agent: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Trust status
    is_trusted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    # Last used
    last_used_at: Mapped[Optional[datetime]] = mapped_column(
        nullable=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="devices",
        lazy="selectin"
    )

    sessions = relationship(
        "Session",
        back_populates="device",
        lazy="selectin"
    )

    refresh_tokens = relationship(
        "RefreshToken",
        back_populates="device",
        lazy="selectin"
    )

    # Properties
    @property
    def is_mobile(self) -> bool:
        """Check if device is mobile."""
        return self.device_type == DeviceType.MOBILE

    @property
    def is_desktop(self) -> bool:
        """Check if device is desktop."""
        return self.device_type == DeviceType.DESKTOP

    @property
    def is_tablet(self) -> bool:
        """Check if device is tablet."""
        return self.device_type == DeviceType.TABLET

    # Methods
    def record_usage(self) -> None:
        """Record device usage."""
        from app.utils.helpers import DateTimeHelper
        self.last_used_at = DateTimeHelper.now_utc()

    def trust(self) -> None:
        """Mark device as trusted."""
        self.is_trusted = True

    def untrust(self) -> None:
        """Mark device as untrusted."""
        self.is_trusted = False

    @classmethod
    def from_request(cls, user_id: UUID, user_agent_string: str, ip_address: str):
        """
        Create device from request information.

        Args:
            user_id: User UUID
            user_agent_string: User agent string
            ip_address: IP address

        Returns:
            Device instance
        """
        from user_agents import parse

        # Parse user agent
        ua = parse(user_agent_string)

        # Determine device type
        if ua.is_mobile:
            device_type = DeviceType.MOBILE
        elif ua.is_tablet:
            device_type = DeviceType.TABLET
        elif ua.is_pc:
            device_type = DeviceType.DESKTOP
        else:
            device_type = DeviceType.UNKNOWN

        # Create device name
        os_info = f"{ua.os.family} {ua.os.version_string}".strip()
        browser_info = f"{ua.browser.family} {ua.browser.version_string}".strip()
        device_name = f"{ua.device.family} - {os_info}".strip()

        return cls(
            user_id=user_id,
            device_name=device_name,
            device_type=device_type,
            device_brand=ua.device.brand,
            device_model=ua.device.model,
            os_name=ua.os.family,
            os_version=ua.os.version_string,
            browser_name=ua.browser.family,
            browser_version=ua.browser.version_string,
            ip_address=ip_address,
            user_agent=user_agent_string
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"Device(id={self.id}, user_id={self.user_id}, "
            f"name={self.device_name}, type={self.device_type.value})"
        )
