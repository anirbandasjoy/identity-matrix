"""
Avatar model - Global media system for avatars.
This is a reusable table that can be referenced from anywhere in the system.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, Integer, Float, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin


class Avatar(Base, SoftDeleteMixin):
    """
    Avatar model - Global media for avatars and profile images.

    This is a GLOBAL table that can be used anywhere in the system:
    - User profile avatars
    - Organization logos
    - Project cover images
    - Any custom entity images

    All entities reference avatars via avatar_id (UUID), not URLs.
    This provides better flexibility and management.

    Attributes:
        id: Unique identifier
        filename: Original filename
        storage_path: File path or URL where image is stored
        file_size: File size in bytes
        mime_type: MIME type (image/jpeg, image/png, etc.)
        width: Image width in pixels
        height: Image height in pixels
        aspect_ratio: Calculated aspect ratio (width/height)
        format: Image format (jpg, png, webp, etc.)
        hash: SHA256 hash for deduplication
        alt_text: Alt text for accessibility
        title: Optional title/description
        is_active: Whether avatar is active (soft delete)
        uploaded_by: User who uploaded the avatar
        upload_ip: IP address of uploader
        meta_data: Additional metadata (EXIF, color palette, etc.)
        created_at: Creation timestamp
        updated_at: Last update timestamp
        deleted_at: Soft delete timestamp
    """

    # File info
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    storage_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )
    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    # Image dimensions
    width: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    height: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    aspect_ratio: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True
    )
    format: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True
    )

    # Deduplication
    hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True
    )

    # Accessibility
    alt_text: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    title: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True
    )

    # Upload info
    uploaded_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    upload_ip: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True
    )

    # Additional metadata
    meta_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Relationships
    uploader = relationship(
        "User",
        foreign_keys=[uploaded_by],
        lazy="selectin"
    )

    profiles = relationship(
        "Profile",
        back_populates="avatar",
        lazy="selectin"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("hash", name="uq_avatar_hash"),
    )

    # Properties
    @property
    def is_image(self) -> bool:
        """Check if file is an image."""
        return self.mime_type.startswith("image/")

    @property
    def extension(self) -> str:
        """Get file extension from format or mime type."""
        if self.format:
            return self.format.lower()
        if self.mime_type:
            return self.mime_type.split("/")[-1].lower()
        return ""

    @property
    def is_square(self) -> bool:
        """Check if image is square."""
        if self.width and self.height:
            return self.width == self.height
        return False

    @property
    def is_portrait(self) -> bool:
        """Check if image is portrait orientation."""
        if self.width and self.height:
            return self.height > self.width
        return False

    @property
    def is_landscape(self) -> bool:
        """Check if image is landscape orientation."""
        if self.width and self.height:
            return self.width > self.height
        return False

    @property
    def is_deleted(self) -> bool:
        """Check if avatar is soft deleted."""
        return not self.is_active or self.deleted_at is not None

    # Methods
    def calculate_dimensions(self) -> None:
        """Calculate aspect_ratio from width and height."""
        if self.width and self.height and self.height > 0:
            self.aspect_ratio = round(self.width / self.height, 4)

    def get_url(self, base_url: Optional[str] = None) -> str:
        """
        Get full URL for the avatar.

        Args:
            base_url: Base URL for the avatar (defaults to storage_path)

        Returns:
            Full URL to the avatar
        """
        if base_url:
            return f"{base_url.rstrip('/')}/{self.storage_path.lstrip('/')}"
        return self.storage_path

    def update_metadata(self, **kwargs) -> None:
        """
        Update metadata fields.

        Args:
            **kwargs: Metadata key-value pairs
        """
        if self.meta_data is None:
            self.meta_data = {}
        self.meta_data.update(kwargs)

    def get_metadata(self, key: str, default=None):
        """
        Get metadata value.

        Args:
            key: Metadata key
            default: Default value if key not found

        Returns:
            Metadata value or default
        """
        if self.meta_data:
            return self.meta_data.get(key, default)
        return default

    def activate(self) -> None:
        """Mark avatar as active."""
        self.is_active = True
        self.deleted_at = None

    def deactivate(self) -> None:
        """Mark avatar as inactive (soft delete)."""
        from app.utils.helpers import DateTimeHelper
        self.is_active = False
        self.deleted_at = DateTimeHelper.now_utc()

    @classmethod
    def create(cls, filename: str, storage_path: str, file_hash: str, **kwargs):
        """
        Create a new avatar.

        Args:
            filename: Original filename
            storage_path: File storage path/URL
            file_hash: SHA256 hash of file
            **kwargs: Additional fields

        Returns:
            Avatar instance
        """
        return cls(
            filename=filename,
            storage_path=storage_path,
            hash=file_hash,
            **kwargs
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"Avatar(id={self.id}, filename={self.filename}, "
            f"format={self.format}, is_active={self.is_active})"
        )
