"""
Avatar service.
Handles avatar upload and management.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime
from pathlib import Path
import hashlib
import json

from fastapi import UploadFile
from PIL import Image
import io

from app.models.media.avatar import Avatar
from app.repositories.media.avatar_repository import AvatarRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.config.settings import settings
from app.utils.exceptions import (
    ValidationException,
    ConflictException,
    NotFoundException
)
from app.config.logging_config import get_logger
from app.utils.helpers import DateTimeHelper, IDGenerator

logger = get_logger(__name__)


class AvatarService:
    """
    Service for avatar management.

    Handles:
    - Avatar upload
    - Image processing
    - Duplicate detection
    - Avatar deletion
    """

    def __init__(
        self,
        avatar_repo: AvatarRepository,
        profile_repo: ProfileRepository,
        activity_repo: ActivityRepository
    ):
        self.avatar_repo = avatar_repo
        self.profile_repo = profile_repo
        self.activity_repo = activity_repo

    async def upload_avatar(
        self,
        file: UploadFile,
        user_id: UUID,
        upload_ip: Optional[str] = None,
        alt_text: Optional[str] = None,
        title: Optional[str] = None
    ) -> Avatar:
        """
        Upload and process an avatar.

        Args:
            file: Uploaded file
            user_id: User uploading
            upload_ip: IP address
            alt_text: Alt text for accessibility
            title: Optional title

        Returns:
            Created avatar

        Raises:
            ValidationException: If file is invalid
            ConflictException: If duplicate file detected
        """
        # Validate file
        await self._validate_file(file)

        # Read file content
        content = await file.read()

        # Calculate hash
        file_hash = hashlib.sha256(content).hexdigest()

        # Check for duplicates
        existing = await self.avatar_repo.get_by_hash(file_hash)
        if existing:
            logger.info(f"Duplicate avatar detected: {existing.id}")
            # Return existing avatar (don't upload again)
            return existing

        # Process image
        image_info = await self._process_image(content)

        # Generate storage path
        filename = f"{IDGenerator.generate_uuid_str()}.{image_info['format']}"
        storage_path = await self._save_file(content, filename, image_info['format'])

        # Create avatar record
        avatar = Avatar(
            filename=file.filename or "avatar",
            storage_path=storage_path,
            file_size=len(content),
            mime_type=file.content_type,
            width=image_info['width'],
            height=image_info['height'],
            aspect_ratio=image_info['aspect_ratio'],
            format=image_info['format'],
            hash=file_hash,
            alt_text=alt_text,
            title=title,
            is_active=True,
            uploaded_by=user_id,
            upload_ip=upload_ip,
            metadata=image_info.get('metadata', {})
        )

        avatar = await self.avatar_repo.create(avatar)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=user_id,
            action="media.avatar.upload",
            resource_type="avatar",
            resource_id=avatar.id,
            ip_address=upload_ip
        )

        logger.info(f"Uploaded avatar {avatar.id} for user {user_id}")

        return avatar

    async def get_avatar(self, avatar_id: UUID) -> Avatar:
        """Get avatar by ID."""
        avatar = await self.avatar_repo.get_by_id(avatar_id)

        if not avatar or not avatar.is_active:
            raise NotFoundException(f"Avatar {avatar_id} not found")

        return avatar

    async def get_avatar_url(self, avatar_id: UUID) -> str:
        """Get avatar URL."""
        avatar = await self.get_avatar(avatar_id)
        return avatar.storage_path

    async def update_avatar_metadata(
        self,
        avatar_id: UUID,
        alt_text: Optional[str] = None,
        title: Optional[str] = None
    ) -> Avatar:
        """Update avatar metadata."""
        avatar = await self.avatar_repo.update_metadata(
            avatar_id,
            alt_text=alt_text,
            title=title
        )

        if not avatar:
            raise NotFoundException(f"Avatar {avatar_id} not found")

        return avatar

    async def delete_avatar(
        self,
        avatar_id: UUID,
        deleted_by: UUID,
        permanent: bool = False
    ) -> bool:
        """Delete avatar (soft or permanent)."""
        if permanent:
            return await self.avatar_repo.permanent_delete(avatar_id, delete_file=True)
        else:
            avatar = await self.avatar_repo.soft_delete(avatar_id)
            return avatar is not None

    async def set_user_avatar(
        self,
        user_id: UUID,
        avatar_id: UUID
    ) -> bool:
        """Set avatar for user profile."""
        avatar = await self.get_avatar(avatar_id)
        profile = await self.profile_repo.set_avatar(user_id, avatar_id)
        return profile is not None

    async def get_user_avatars(
        self,
        user_id: UUID
    ) -> List[Avatar]:
        """Get all avatars uploaded by user."""
        return await self.avatar_repo.get_user_avatars(user_id)

    async def _validate_file(self, file: UploadFile):
        """Validate uploaded file."""
        # Check content type
        if file.content_type not in settings.ALLOWED_AVATAR_MIME_TYPES:
            raise ValidationException(
                f"Invalid file type. Allowed: {', '.join(settings.ALLOWED_AVATAR_FORMATS)}"
            )

        # Check filename extension
        if file.filename:
            ext = file.filename.split('.')[-1].lower()
            if ext not in settings.ALLOWED_AVATAR_FORMATS:
                raise ValidationException(
                    f"Invalid file extension. Allowed: {', '.join(settings.ALLOWED_AVATAR_FORMATS)}"
                )

    async def _process_image(self, content: bytes) -> dict:
        """Process image and extract metadata."""
        try:
            image = Image.open(io.BytesIO(content))

            width, height = image.size
            aspect_ratio = width / height if height > 0 else 0
            format = image.format.lower() if image.format else 'jpg'

            # Extract EXIF data
            metadata = {}
            if hasattr(image, '_getexif'):
                try:
                    exif = image._getexif()
                    if exif:
                        metadata['exif'] = {str(k): str(v) for k, v in exif.items()}
                except:
                    pass

            return {
                'width': width,
                'height': height,
                'aspect_ratio': aspect_ratio,
                'format': format,
                'metadata': metadata
            }

        except Exception as e:
            logger.error(f"Failed to process image: {e}")
            raise ValidationException("Failed to process image")

    async def _save_file(
        self,
        content: bytes,
        filename: str,
        format: str
    ) -> str:
        """Save file to storage."""
        upload_dir = Path(settings.AVATAR_UPLOAD_PATH)
        upload_dir.mkdir(parents=True, exist_ok=True)

        file_path = upload_dir / filename

        # Save file
        with open(file_path, 'wb') as f:
            f.write(content)

        # Return relative path or URL
        return f"/{settings.AVATAR_URL_PATH}/{filename}"

    async def check_duplicate(
        self,
        file_hash: str
    ) -> Optional[Avatar]:
        """Check if file hash exists."""
        return await self.avatar_repo.get_by_hash(file_hash)


__all__ = ["AvatarService"]
