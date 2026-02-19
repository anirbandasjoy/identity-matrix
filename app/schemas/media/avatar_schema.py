"""
Avatar schemas.
Request and response models for Avatar operations.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl

from app.schemas.base import UUIDModel, TimestampModel


# ========== Response Schemas ==========

class AvatarResponse(UUIDModel, TimestampModel):
    """Avatar response model."""
    filename: str = Field(..., description="Original filename")
    storage_path: str = Field(..., description="File storage path/URL")
    file_size: int = Field(..., description="File size in bytes", ge=0)
    mime_type: str = Field(..., description="MIME type (image/jpeg, etc.)")
    width: Optional[int] = Field(default=None, description="Image width in pixels", ge=0)
    height: Optional[int] = Field(default=None, description="Image height in pixels", ge=0)
    aspect_ratio: Optional[float] = Field(default=None, description="Aspect ratio (width/height)", ge=0)
    format: str = Field(..., description="Image format (jpg, png, webp, etc.)")
    hash: str = Field(..., description="SHA256 hash for deduplication")
    alt_text: Optional[str] = Field(default=None, description="Alt text for accessibility")
    title: Optional[str] = Field(default=None, description="Optional title")
    is_active: bool = Field(..., description="Whether avatar is active (not deleted)")

    @property
    def file_size_mb(self) -> float:
        """Get file size in MB."""
        return self.file_size / (1024 * 1024)

    @property
    def url(self) -> str:
        """Get avatar URL."""
        return self.storage_path

    @property
    def is_deleted(self) -> bool:
        """Check if avatar is deleted."""
        return not self.is_active or self.deleted_at is not None

    class Config:
        from_attributes = True


class AvatarDetailResponse(AvatarResponse):
    """Detailed avatar response with extended metadata."""
    uploaded_by: Optional[UUID] = Field(default=None, description="User who uploaded")
    upload_ip: Optional[str] = Field(default=None, description="Upload IP address")
    metadata: dict = Field(default_factory=dict, description="Additional metadata (EXIF, etc.)")
    thumbnails: dict = Field(default_factory=dict, description="Thumbnail URLs if available")
    is_duplicate: bool = Field(default=False, description="Whether this is a duplicate file")

    class Config:
        from_attributes = True


class AvatarUploadResponse(BaseModel):
    """Avatar upload response."""
    avatar: AvatarResponse = Field(..., description="Uploaded avatar info")
    url: str = Field(..., description="Direct URL to avatar")
    message: str = Field(default="Avatar uploaded successfully", description="Success message")
    is_duplicate: bool = Field(default=False, description="Whether this was a duplicate upload")


class AvatarListResponse(BaseModel):
    """Paginated list of avatars."""
    avatars: List[AvatarResponse]
    total: int
    total_size_mb: float = Field(..., description="Total storage used in MB")


# ========== Create/Update Schemas ==========

class AvatarUpload(BaseModel):
    """Avatar upload request metadata (file is sent as multipart)."""
    alt_text: Optional[str] = Field(default=None, max_length=255, description="Alt text")
    title: Optional[str] = Field(default=None, max_length=255, description="Title")


class AvatarUpdate(BaseModel):
    """Avatar metadata update request."""
    alt_text: Optional[str] = Field(default=None, max_length=255)
    title: Optional[str] = Field(default=None, max_length=255)


# ========== Processing Info ==========

class AvatarProcessingInfo(BaseModel):
    """Avatar processing information (internal)."""
    original_filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    width: Optional[int] = Field(default=None)
    height: Optional[int] = Field(default=None)
    format: str = Field(..., description="Image format")
    hash: str = Field(..., description="SHA256 hash")
    is_valid: bool = Field(..., description="Whether file is valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")


# ========== Set Avatar Request ==========

class SetProfileAvatarRequest(BaseModel):
    """Set avatar for current user's profile."""
    avatar_id: UUID = Field(..., description="Avatar ID to set")


class CheckDuplicateResponse(BaseModel):
    """Duplicate check response."""
    is_duplicate: bool = Field(..., description="Whether file is a duplicate")
    existing_avatar: Optional[AvatarResponse] = Field(default=None, description="Existing avatar if duplicate")


__all__ = [
    "AvatarResponse",
    "AvatarDetailResponse",
    "AvatarUploadResponse",
    "AvatarListResponse",
    "AvatarUpload",
    "AvatarUpdate",
    "AvatarProcessingInfo",
    "SetProfileAvatarRequest",
    "CheckDuplicateResponse",
]
