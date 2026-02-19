"""
Activity schemas.
Request and response models for Activity logging operations.
"""

from datetime import datetime
from typing import Optional, List, Any
from uuid import UUID
from pydantic import BaseModel, Field

from app.schemas.base import UUIDModel, TimestampModel


# ========== Activity Action Constants ==========

class ActivityAction:
    """Common activity actions."""
    # Auth actions
    REGISTER = "user.register"
    LOGIN = "user.login"
    LOGOUT = "user.logout"
    LOGIN_FAILED = "user.login_failed"

    # User actions
    PROFILE_UPDATE = "user.profile.update"
    PASSWORD_CHANGE = "user.password.change"
    PASSWORD_RESET = "user.password.reset"
    EMAIL_VERIFY = "user.email.verify"
    PHONE_VERIFY = "user.phone.verify"
    IDENTITY_ADD = "user.identity.add"
    IDENTITY_REMOVE = "user.identity.remove"

    # Device/Session actions
    DEVICE_REGISTER = "device.register"
    DEVICE_TRUST = "device.trust"
    DEVICE_REVOKE = "device.revoke"
    SESSION_TERMINATE = "session.terminate"

    # Admin actions
    USER_SUSPEND = "admin.user.suspend"
    USER_ACTIVATE = "admin.user.activate"
    USER_SOFT_DELETE = "admin.user.soft_delete"
    USER_RECOVER = "admin.user.recover"
    USER_TERMINATE = "admin.user.terminate"
    ROLE_ASSIGN = "admin.role.assign"
    ROLE_REVOKE = "admin.role.revoke"

    # Media actions
    AVATAR_UPLOAD = "media.avatar.upload"
    AVATAR_DELETE = "media.avatar.delete"

    # Security actions
    SUSPICIOUS_ACTIVITY = "security.suspicious"
    RATE_LIMIT_EXCEEDED = "security.rate_limit"
    UNAUTHORIZED_ACCESS = "security.unauthorized"


# ========== Response Schemas ==========

class ActivityResponse(UUIDModel, TimestampModel):
    """Activity response model."""
    user_id: Optional[UUID] = Field(default=None, description="User ID (None for system activities)")
    action: str = Field(..., description="Action performed")
    resource_type: Optional[str] = Field(default=None, description="Resource type affected")
    resource_id: Optional[UUID] = Field(default=None, description="Resource ID affected")
    metadata: dict = Field(default_factory=dict, description="Additional metadata")
    ip_address: Optional[str] = Field(default=None, description="IP address")
    user_agent: Optional[str] = Field(default=None, description="User agent")
    location: Optional[dict] = Field(default=None, description="Geolocation data")
    severity: str = Field(default="info", description="Severity level (info, warning, error)")

    @property
    def action_category(self) -> str:
        """Get action category (user, admin, security, media)."""
        if "." in self.action:
            return self.action.split(".")[0]
        return "unknown"

    class Config:
        from_attributes = True


class ActivityDetailResponse(ActivityResponse):
    """Detailed activity response with user info."""
    user: Optional["UserResponse"] = Field(default=None, description="User who performed action")
    actor: Optional[str] = Field(default=None, description="Actor description")

    class Config:
        from_attributes = True


class ActivityListResponse(BaseModel):
    """Paginated list of activities."""
    activities: List[ActivityResponse]
    total: int


class UserActivitySummary(BaseModel):
    """User activity summary."""
    user_id: UUID = Field(..., description="User ID")
    total_activities: int = Field(..., description="Total activity count")
    login_count: int = Field(default=0, description="Number of logins")
    failed_login_count: int = Field(default=0, description="Number of failed logins")
    last_activity: Optional[datetime] = Field(default=None, description="Last activity timestamp")
    last_login: Optional[datetime] = Field(default=None, description="Last login timestamp")
    last_ip: Optional[str] = Field(default=None, description="Last IP address")
    active_sessions: int = Field(default=0, description="Number of active sessions")


class SecurityAuditResponse(BaseModel):
    """Security audit report."""
    period_start: datetime = Field(..., description="Report start time")
    period_end: datetime = Field(..., description="Report end time")
    total_events: int = Field(..., description="Total security events")
    failed_logins: int = Field(default=0, description="Failed login attempts")
    suspicious_activities: int = Field(default=0, description="Suspicious activity count")
    unauthorized_access: int = Field(default=0, description="Unauthorized access attempts")
    unique_ips: int = Field(default=0, description="Unique IP addresses")
    top_ips: List[dict] = Field(default_factory=list, description="Top IP addresses")
    top_users: List[dict] = Field(default_factory=list, description="Most active users")


# ========== Filter Schemas ==========

class ActivityFilter(BaseModel):
    """Activity filter parameters."""
    user_id: Optional[UUID] = Field(default=None, description="Filter by user")
    action: Optional[str] = Field(default=None, description="Filter by action")
    resource_type: Optional[str] = Field(default=None, description="Filter by resource type")
    resource_id: Optional[UUID] = Field(default=None, description="Filter by resource ID")
    severity: Optional[str] = Field(default=None, description="Filter by severity")
    ip_address: Optional[str] = Field(default=None, description="Filter by IP address")
    date_from: Optional[datetime] = Field(default=None, description="Filter start date")
    date_to: Optional[datetime] = Field(default=None, description="Filter end date")
    search: Optional[str] = Field(default=None, description="Search in metadata")


class SecurityEventFilter(ActivityFilter):
    """Security event filter parameters."""
    include_failed_logins: bool = Field(default=True, description="Include failed logins")
    include_suspicious: bool = Field(default=True, description="Include suspicious activities")
    include_unauthorized: bool = Field(default=True, description="Include unauthorized access")


# ========== Create Schemas ==========

class ActivityCreate(BaseModel):
    """Activity creation request (internal)."""
    user_id: Optional[UUID] = Field(default=None, description="User ID")
    action: str = Field(..., description="Action performed")
    resource_type: Optional[str] = Field(default=None, description="Resource type")
    resource_id: Optional[UUID] = Field(default=None, description="Resource ID")
    metadata: dict = Field(default_factory=dict, description="Additional metadata")
    ip_address: Optional[str] = Field(default=None, description="IP address")
    user_agent: Optional[str] = Field(default=None, description="User agent")
    severity: str = Field(default="info", description="Severity level")


class BulkActivityCreate(BaseModel):
    """Bulk activity creation (internal)."""
    activities: List[ActivityCreate] = Field(..., min_length=1, description="List of activities")


__all__ = [
    "ActivityAction",
    "ActivityResponse",
    "ActivityDetailResponse",
    "ActivityListResponse",
    "UserActivitySummary",
    "SecurityAuditResponse",
    "ActivityFilter",
    "SecurityEventFilter",
    "ActivityCreate",
    "BulkActivityCreate",
]
