"""
Session schemas.
Request and response models for Session operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field

from app.schemas.base import UUIDModel, TimestampModel


# ========== Response Schemas ==========

class SessionResponse(UUIDModel, TimestampModel):
    """Session response model."""
    user_id: UUID = Field(..., description="Associated user ID")
    device_id: Optional[UUID] = Field(default=None, description="Associated device ID")
    refresh_token_id: Optional[UUID] = Field(default=None, description="Associated refresh token ID")
    ip_address: str = Field(..., description="Session IP address")
    user_agent: str = Field(..., description="Session user agent")
    login_at: datetime = Field(..., description="Login timestamp")
    logout_at: Optional[datetime] = Field(default=None, description="Logout timestamp")
    last_activity_at: Optional[datetime] = Field(default=None, description="Last activity timestamp")
    is_active: bool = Field(..., description="Whether session is active")

    @property
    def duration_seconds(self) -> Optional[int]:
        """Get session duration in seconds."""
        if self.login_at:
            end = self.logout_at or self.last_activity_at or datetime.utcnow()
            return int((end - self.login_at).total_seconds())
        return None

    @property
    def is_expired(self) -> bool:
        """Check if session is expired."""
        if not self.is_active:
            return True
        if self.last_activity_at:
            from app.config.settings import settings
            from app.utils.helpers import DateTimeHelper

            expiry = DateTimeHelper.now_utc() - settings.SESSION_EXPIRE_MINUTES
            return self.last_activity_at < expiry
        return False

    class Config:
        from_attributes = True


class SessionDetailResponse(SessionResponse):
    """Detailed session response with device info."""
    device: Optional["DeviceResponse"] = Field(default=None, description="Session device")
    location: Optional[dict] = Field(default=None, description="Geolocation info")

    class Config:
        from_attributes = True


class SessionListResponse(BaseModel):
    """List of user sessions."""
    sessions: list[SessionResponse]
    total: int
    active_count: int


class CurrentSessionResponse(BaseModel):
    """Current active session response."""
    session: SessionResponse
    user: "UserResponse"
    permissions: list[str] = Field(default_factory=list, description="User permissions")
    expires_at: datetime = Field(..., description="Token expiration time")


# ========== Create Schemas ==========

class SessionCreate(BaseModel):
    """Session creation request (internal)."""
    user_id: UUID = Field(..., description="User ID")
    device_id: Optional[UUID] = Field(default=None, description="Device ID")
    refresh_token_id: Optional[UUID] = Field(default=None, description="Refresh token ID")
    ip_address: str = Field(..., description="IP address")
    user_agent: str = Field(..., description="User agent")


# ========== Filter Schemas ==========

class SessionFilter(BaseModel):
    """Session filter parameters."""
    is_active: Optional[bool] = Field(default=None, description="Filter by active status")
    device_id: Optional[UUID] = Field(default=None, description="Filter by device")


__all__ = [
    "SessionResponse",
    "SessionDetailResponse",
    "SessionListResponse",
    "CurrentSessionResponse",
    "SessionCreate",
    "SessionFilter",
]
