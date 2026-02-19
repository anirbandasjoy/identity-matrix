"""
User schemas.
Request and response models for User operations.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.config.constants import UserStatus
from app.schemas.base import TimestampModel, UUIDModel


# ========== Response Schemas ==========

class UserResponse(UUIDModel, TimestampModel):
    """User response model."""
    status: UserStatus = Field(..., description="User account status")
    metadata: dict = Field(default_factory=dict, description="Additional metadata")
    is_active: bool = Field(..., description="Whether the user is active")
    is_suspended: bool = Field(..., description="Whether the user is suspended")
    is_deleted: bool = Field(..., description="Whether the user is soft deleted")

    class Config:
        from_attributes = True


class UserDetailResponse(UserResponse):
    """Detailed user response with profile info."""
    profile: Optional["ProfileResponse"] = Field(default=None, description="User profile")
    identities: List["IdentityResponse"] = Field(default_factory=list, description="User identities")
    roles: List[str] = Field(default_factory=list, description="User role slugs")

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """Paginated list of users."""
    users: List[UserResponse]
    total: int


# ========== Update Schemas ==========

class UserStatusUpdate(BaseModel):
    """User status update request."""
    status: UserStatus = Field(..., description="New user status")
    reason: Optional[str] = Field(default=None, description="Reason for status change")


class UserMetadataUpdate(BaseModel):
    """User metadata update."""
    metadata: dict = Field(..., description="Updated metadata")


# ========== Filter Schemas ==========

class UserFilter(BaseModel):
    """User filter parameters."""
    status: Optional[UserStatus] = Field(default=None, description="Filter by status")
    search: Optional[str] = Field(default=None, description="Search by email/username/name")
    is_active: Optional[bool] = Field(default=None, description="Filter by active status")
    is_deleted: Optional[bool] = Field(default=None, description="Include deleted users")


# Forward references resolution
from app.schemas.user.profile_schema import ProfileResponse
from app.schemas.user.identity_schema import IdentityResponse

UserDetailResponse.model_rebuild()


__all__ = [
    "UserResponse",
    "UserDetailResponse",
    "UserListResponse",
    "UserStatusUpdate",
    "UserMetadataUpdate",
    "UserFilter",
]
