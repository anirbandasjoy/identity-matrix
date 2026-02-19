"""
Device schemas.
Request and response models for Device operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field

from app.schemas.base import UUIDModel, TimestampModel


# ========== Response Schemas ==========

class DeviceResponse(UUIDModel, TimestampModel):
    """Device response model."""
    user_id: UUID = Field(..., description="Associated user ID")
    device_name: str = Field(..., description="User-provided device name")
    device_type: Optional[str] = Field(default=None, description="Device type (mobile/desktop/tablet)")
    device_brand: Optional[str] = Field(default=None, description="Device brand")
    device_model: Optional[str] = Field(default=None, description="Device model")
    os_name: Optional[str] = Field(default=None, description="Operating system name")
    os_version: Optional[str] = Field(default=None, description="Operating system version")
    browser_name: Optional[str] = Field(default=None, description="Browser name")
    browser_version: Optional[str] = Field(default=None, description="Browser version")
    ip_address: str = Field(..., description="IP address")
    user_agent: str = Field(..., description="User agent string")
    is_trusted: bool = Field(default=False, description="Whether device is trusted")
    last_seen_at: Optional[datetime] = Field(default=None, description="Last activity timestamp")

    @property
    def device_fingerprint(self) -> str:
        """Generate device fingerprint for display."""
        parts = [self.device_type or "Unknown"]
        if self.os_name:
            parts.append(self.os_name)
        if self.browser_name:
            parts.append(self.browser_name)
        return " - ".join(parts)

    class Config:
        from_attributes = True


class DeviceListResponse(BaseModel):
    """List of user devices."""
    devices: list[DeviceResponse]
    total: int
    trusted_count: int


# ========== Create Schemas ==========

class DeviceCreate(BaseModel):
    """Device creation request (internal)."""
    device_name: str = Field(..., description="Device name")
    device_type: Optional[str] = Field(default=None, description="Device type")
    device_brand: Optional[str] = Field(default=None, description="Device brand")
    device_model: Optional[str] = Field(default=None, description="Device model")
    os_name: Optional[str] = Field(default=None, description="OS name")
    os_version: Optional[str] = Field(default=None, description="OS version")
    browser_name: Optional[str] = Field(default=None, description="Browser name")
    browser_version: Optional[str] = Field(default=None, description="Browser version")
    ip_address: str = Field(..., description="IP address")
    user_agent: str = Field(..., description="User agent")


class DeviceRegisterRequest(BaseModel):
    """Device registration request (user-facing)."""
    device_name: str = Field(..., min_length=1, max_length=100, description="Custom device name")
    is_trusted: bool = Field(default=False, description="Mark as trusted")


# ========== Update Schemas ==========

class DeviceUpdate(BaseModel):
    """Device update request."""
    device_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    is_trusted: Optional[bool] = Field(default=None)


class DeviceTrustUpdate(BaseModel):
    """Device trust update."""
    is_trusted: bool = Field(..., description="Trust status")


__all__ = [
    "DeviceResponse",
    "DeviceListResponse",
    "DeviceCreate",
    "DeviceRegisterRequest",
    "DeviceUpdate",
    "DeviceTrustUpdate",
]
