"""
Identity schemas.
Request and response models for Identity operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.config.constants import IdentityType
from app.schemas.base import UUIDModel, TimestampModel


# ========== Response Schemas ==========

class IdentityResponse(UUIDModel, TimestampModel):
    """Identity response model."""
    user_id: UUID = Field(..., description="Associated user ID")
    identity_type: IdentityType = Field(..., description="Type of identity")
    identifier: str = Field(..., description="Identifier (email/phone/username)")
    is_verified: bool = Field(..., description="Whether identity is verified")
    is_primary: bool = Field(..., description="Whether this is the primary identity")
    oauth_provider: Optional[str] = Field(default=None, description="OAuth provider name")
    last_verified_at: Optional[datetime] = Field(default=None, description="Last verification timestamp")

    # Email is masked for non-owners
    @property
    def masked_identifier(self) -> str:
        """Get masked identifier for privacy."""
        if self.identity_type == IdentityType.EMAIL and "@" in self.identifier:
            local, domain = self.identifier.split("@", 1)
            if len(local) > 2:
                return f"{local[0]}{'*' * (len(local) - 2)}{local[-1]}@{domain}"
            return f"{'*' * len(local)}@{domain}"
        elif self.identity_type == IdentityType.PHONE:
            if len(self.identifier) > 4:
                return f"{'*' * (len(self.identifier) - 4)}{self.identifier[-4:]}"
        return self.identifier

    class Config:
        from_attributes = True


class IdentityListResponse(BaseModel):
    """List of identities for a user."""
    identities: list[IdentityResponse]
    primary: Optional[IdentityResponse] = Field(default=None, description="Primary identity")


# ========== Create Schemas ==========

class IdentityCreate(BaseModel):
    """Base identity creation request."""
    identity_type: IdentityType = Field(..., description="Type of identity to create")

    @field_validator("identity_type")
    @classmethod
    def validate_identity_type(cls, v: IdentityType) -> IdentityType:
        """Validate identity type."""
        return v


class EmailIdentityCreate(IdentityCreate):
    """Email identity creation."""
    identity_type: IdentityType = Field(default=IdentityType.EMAIL, description="Must be EMAIL")
    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=8, max_length=100, description="Password")
    is_primary: bool = Field(default=False, description="Set as primary identity")

    @field_validator("identity_type")
    @classmethod
    def validate_type(cls, v: IdentityType) -> IdentityType:
        if v != IdentityType.EMAIL:
            raise ValueError("identity_type must be EMAIL for email identity")
        return v


class PhoneIdentityCreate(IdentityCreate):
    """Phone identity creation."""
    identity_type: IdentityType = Field(default=IdentityType.PHONE, description="Must be PHONE")
    phone: str = Field(..., min_length=10, max_length=20, description="Phone number")
    password: str = Field(..., min_length=8, max_length=100, description="Password")
    is_primary: bool = Field(default=False, description="Set as primary identity")

    @field_validator("identity_type")
    @classmethod
    def validate_type(cls, v: IdentityType) -> IdentityType:
        if v != IdentityType.PHONE:
            raise ValueError("identity_type must be PHONE for phone identity")
        return v


class UsernameIdentityCreate(IdentityCreate):
    """Username identity creation."""
    identity_type: IdentityType = Field(default=IdentityType.USERNAME, description="Must be USERNAME")
    username: str = Field(..., min_length=3, max_length=50, pattern="^[a-zA-Z0-9_-]+$", description="Username")
    password: str = Field(..., min_length=8, max_length=100, description="Password")
    is_primary: bool = Field(default=False, description="Set as primary identity")

    @field_validator("identity_type")
    @classmethod
    def validate_type(cls, v: IdentityType) -> IdentityType:
        if v != IdentityType.USERNAME:
            raise ValueError("identity_type must be USERNAME for username identity")
        return v


class OAuthIdentityCreate(IdentityCreate):
    """OAuth identity creation (internal use)."""
    identity_type: IdentityType = Field(..., description="OAuth provider type")
    oauth_provider: str = Field(..., description="Provider name (google/github)")
    oauth_subject_id: str = Field(..., description="OAuth user ID from provider")
    is_primary: bool = Field(default=False, description="Set as primary identity")


# ========== Update Schemas ==========

class IdentityUpdate(BaseModel):
    """Identity update request."""
    is_primary: bool = Field(..., description="Set as primary identity")


class IdentityVerifyRequest(BaseModel):
    """Identity verification request."""
    code: str = Field(..., min_length=4, max_length=10, description="Verification code")


# ========== Filter Schemas ==========

class IdentityFilter(BaseModel):
    """Identity filter parameters."""
    identity_type: Optional[IdentityType] = Field(default=None)
    is_verified: Optional[bool] = Field(default=None)
    is_primary: Optional[bool] = Field(default=None)


__all__ = [
    "IdentityResponse",
    "IdentityListResponse",
    "IdentityCreate",
    "EmailIdentityCreate",
    "PhoneIdentityCreate",
    "UsernameIdentityCreate",
    "OAuthIdentityCreate",
    "IdentityUpdate",
    "IdentityVerifyRequest",
    "IdentityFilter",
]
