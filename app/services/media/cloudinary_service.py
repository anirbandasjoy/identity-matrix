"""
Cloudinary service for avatar upload.
Handles image upload to Cloudinary cloud storage.
"""

from typing import Optional, Dict, Any
from uuid import UUID
import hashlib
import io

from fastapi import UploadFile
from PIL import Image
import cloudinary
import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError

from app.models.media.avatar import Avatar
from app.repositories.media.avatar_repository import AvatarRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.config.settings import settings
from app.utils.exceptions import (
    ValidationException,
    ConflictException,
    NotFoundException
)
from app.config.logging_config import get_logger

logger = get_logger(__name__)


# Configure Cloudinary
cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True
)


class CloudinaryService:
    """
    Service for Cloudinary avatar management.

    Handles:
    - Avatar upload to Cloudinary
    - Image processing
    - Duplicate detection via hash
    - Avatar deletion from Cloudinary
    """

    def __init__(
        self,
        avatar_repo: AvatarRepository,
        profile_repo: Optional[ProfileRepository] = None
    ):
        self.avatar_repo = avatar_repo
        self.profile_repo = profile_repo

    async def upload_avatar(
        self,
        file: UploadFile,
        uploaded_by: UUID,
        alt_text: Optional[str] = None,
        title: Optional[str] = None
    ) -> Avatar:
        """
        Upload avatar to Cloudinary.

        Args:
            file: Uploaded file
            uploaded_by: User ID who uploaded
            alt_text: Optional alt text for accessibility
            title: Optional title

        Returns:
            Avatar model instance

        Raises:
            ValidationException: If file is invalid
            ConflictException: If duplicate file exists
        """
        # Validate file
        await self._validate_file(file)

        # Read file
        contents = await file.read()

        # Calculate hash for duplicate detection
        file_hash = hashlib.sha256(contents).hexdigest()

        # Check for duplicates
        existing = await self.avatar_repo.get_by_hash(file_hash)
        if existing:
            logger.info(f"Duplicate avatar detected: {existing.id}")
            raise ConflictException(
                f"Avatar already exists with ID: {existing.id}"
            )

        # Process image to get dimensions
        dimensions = await self._get_image_dimensions(contents)

        # Upload to Cloudinary
        try:
            result = cloudinary.uploader.upload(
                io.BytesIO(contents),
                folder="auth2x/avatars",
                resource_type="image",
                public_id=f"{uploaded_by}/{file_hash[:8]}",
                overwrite=True,
                eager=[
                    {"width": 64, "height": 64, "crop": "fill", "quality": "auto"},
                    {"width": 128, "height": 128, "crop": "fill", "quality": "auto"},
                    {"width": 256, "height": 256, "crop": "fill", "quality": "auto"},
                ],
                transformation=[
                    {"quality": "auto", "fetch_format": "auto"}
                ]
            )

            logger.info(f"Cloudinary upload successful: {result['public_id']}")

        except CloudinaryError as e:
            logger.error(f"Cloudinary upload failed: {str(e)}")
            raise ValidationException(f"Failed to upload image: {str(e)}")

        # Create avatar record
        avatar = Avatar(
            filename=file.filename,
            storage_path=result['secure_url'],
            file_size=len(contents),
            mime_type=file.content_type,
            width=dimensions['width'],
            height=dimensions['height'],
            aspect_ratio=round(dimensions['width'] / dimensions['height'], 4),
            format=result['format'] or file.filename.split('.')[-1].lower(),
            hash=file_hash,
            alt_text=alt_text,
            title=title,
            uploaded_by=uploaded_by,
            meta_data={
                "public_id": result['public_id'],
                "version": result['version'],
                "signature": result['signature'],
                "resource_type": result['resource_type'],
                "created_at": result['created_at'],
                "bytes": result['bytes'],
                "eager": result.get('eager', [])
            }
        )

        # Save to database
        avatar = await self.avatar_repo.create(avatar)

        logger.info(f"Avatar created: {avatar.id}")
        return avatar

    async def delete_avatar(self, avatar_id: UUID, permanent: bool = False) -> None:
        """
        Delete avatar from Cloudinary and database.

        Args:
            avatar_id: Avatar ID
            permanent: If True, permanently delete from Cloudinary
        """
        avatar = await self.avatar_repo.get_by_id(avatar_id)
        if not avatar:
            raise NotFoundException("Avatar not found")

        # Get public_id from metadata
        public_id = avatar.meta_data.get('public_id') if avatar.meta_data else None

        if public_id and permanent:
            try:
                # Delete from Cloudinary
                cloudinary.uploader.destroy(
                    public_id,
                    resource_type="image",
                    invalidate=True
                )
                logger.info(f"Deleted from Cloudinary: {public_id}")
            except CloudinaryError as e:
                logger.error(f"Failed to delete from Cloudinary: {str(e)}")

        # Soft delete from database
        await self.avatar_repo.soft_delete(avatar_id)

        logger.info(f"Avatar deleted: {avatar_id}")

    async def get_avatar_url(self, avatar_id: UUID, transformation: Optional[Dict[str, Any]] = None) -> str:
        """
        Get avatar URL with optional transformation.

        Args:
            avatar_id: Avatar ID
            transformation: Optional Cloudinary transformation

        Returns:
            Avatar URL
        """
        avatar = await self.avatar_repo.get_by_id(avatar_id)
        if not avatar:
            raise NotFoundException("Avatar not found")

        if not avatar.is_active:
            raise NotFoundException("Avatar has been deleted")

        # Apply transformation if provided
        if transformation and avatar.meta_data and avatar.meta_data.get('public_id'):
            url = cloudinary.utils.cloudinary_url(
                avatar.meta_data['public_id'],
                transformation=transformation
            )
            return url

        return avatar.storage_path

    async def update_avatar_metadata(
        self,
        avatar_id: UUID,
        alt_text: Optional[str] = None,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Avatar:
        """
        Update avatar metadata.

        Args:
            avatar_id: Avatar ID
            alt_text: New alt text
            title: New title
            metadata: Additional metadata

        Returns:
            Updated avatar
        """
        avatar = await self.avatar_repo.get_by_id(avatar_id)
        if not avatar:
            raise NotFoundException("Avatar not found")

        update_data = {}
        if alt_text is not None:
            update_data['alt_text'] = alt_text
        if title is not None:
            update_data['title'] = title
        if metadata is not None:
            current_meta = avatar.meta_data or {}
            current_meta.update(metadata)
            update_data['meta_data'] = current_meta

        updated_avatar = await self.avatar_repo.update(avatar_id, update_data)
        logger.info(f"Avatar metadata updated: {avatar_id}")
        return updated_avatar

    async def _validate_file(self, file: UploadFile) -> None:
        """Validate uploaded file."""
        if not file.filename:
            raise ValidationException("No filename provided")

        # Check file extension
        file_ext = file.filename.split('.')[-1].lower()
        allowed_formats = ['jpg', 'jpeg', 'png', 'webp', 'gif']

        if file_ext not in allowed_formats:
            raise ValidationException(
                f"Invalid file format: {file_ext}. "
                f"Allowed: {', '.join(allowed_formats)}"
            )

        # Check content type
        if file.content_type and not file.content_type.startswith('image/'):
            raise ValidationException(
                f"Invalid content type: {file.content_type}. "
                "Only images are allowed."
            )

    async def _get_image_dimensions(self, contents: bytes) -> Dict[str, int]:
        """Get image dimensions from file contents."""
        try:
            image = Image.open(io.BytesIO(contents))
            width, height = image.size
            return {"width": width, "height": height}
        except Exception as e:
            logger.error(f"Failed to get image dimensions: {str(e)}")
            # Default dimensions if image processing fails
            return {"width": 0, "height": 0}

    async def get_user_avatars(self, user_id: UUID) -> list[Avatar]:
        """
        Get all avatars uploaded by a user.

        Args:
            user_id: User ID

        Returns:
            List of avatars
        """
        avatars = await self.avatar_repo.get_user_avatars(user_id)
        # Filter out soft-deleted avatars
        return [a for a in avatars if a.is_active]

    async def detect_duplicate(self, file: UploadFile) -> Optional[Avatar]:
        """
        Check if file already exists by hash.

        Args:
            file: Uploaded file

        Returns:
            Existing avatar if duplicate, None otherwise
        """
        contents = await file.read()
        file_hash = hashlib.sha256(contents).hexdigest()

        return await self.avatar_repo.get_by_hash(file_hash)


__all__ = ["CloudinaryService"]
