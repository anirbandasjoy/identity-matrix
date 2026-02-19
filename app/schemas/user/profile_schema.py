"""
Profile schemas.
Request and response models for Profile operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.base import UUIDModel, TimestampModel


# ========== Response Schemas ==========

class ProfileResponse(UUIDModel, TimestampModel):
    """Profile response model."""
    user_id: UUID = Field(..., description="Associated user ID")
    display_name: str = Field(..., description="Display name")
    first_name: Optional[str] = Field(default=None, description="First name")
    last_name: Optional[str] = Field(default=None, description="Last name")
    bio: Optional[str] = Field(default=None, max_length=500, description="Short biography")
    avatar_id: Optional[UUID] = Field(default=None, description="Avatar ID")
    locale: str = Field(default="en-US", description="Locale preference")
    timezone: str = Field(default="UTC", description="Timezone preference")
    language: str = Field(default="en", description="Language preference")

    @property
    def full_name(self) -> str:
        """Get full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.display_name

    class Config:
        from_attributes = True


class ProfileWithAvatarResponse(ProfileResponse):
    """Profile response with avatar info."""
    avatar_url: Optional[str] = Field(default=None, description="Avatar URL")
    avatar: Optional["AvatarResponse"] = Field(default=None, description="Avatar details")

    class Config:
        from_attributes = True


# ========== Create/Update Schemas ==========

class ProfileCreate(BaseModel):
    """Profile creation request."""
    display_name: str = Field(..., min_length=1, max_length=100, description="Display name")
    first_name: Optional[str] = Field(default=None, max_length=100, description="First name")
    last_name: Optional[str] = Field(default=None, max_length=100, description="Last name")
    bio: Optional[str] = Field(default=None, max_length=500, description="Short biography")
    locale: str = Field(default="en-US", description="Locale preference")
    timezone: str = Field(default="UTC", description="Timezone preference")
    language: str = Field(default="en", description="Language preference")

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, v: str) -> str:
        """Validate display name is not just whitespace."""
        if v.strip():
            return v
        raise ValueError("Display name cannot be empty")


class ProfileUpdate(BaseModel):
    """Profile update request."""
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    bio: Optional[str] = Field(default=None, max_length=500)
    locale: Optional[str] = Field(default=None)
    timezone: Optional[str] = Field(default=None)
    language: Optional[str] = Field(default=None)
    avatar_id: Optional[UUID] = Field(default=None, description="Set avatar by ID")


class ProfilePartialUpdate(BaseModel):
    """Partial profile update (all fields optional)."""
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    bio: Optional[str] = Field(default=None, max_length=500)
    avatar_id: Optional[UUID] = Field(default=None)


class PreferencesUpdate(BaseModel):
    """Preferences update request."""
    locale: Optional[str] = Field(default=None)
    timezone: Optional[str] = Field(default=None)
    language: Optional[str] = Field(default=None)


# Forward reference resolution
from app.schemas.media.avatar_schema import AvatarResponse

ProfileWithAvatarResponse.model_rebuild()


__all__ = [
    "ProfileResponse",
    "ProfileWithAvatarResponse",
    "ProfileCreate",
    "ProfileUpdate",
    "ProfilePartialUpdate",
    "PreferencesUpdate",
]
