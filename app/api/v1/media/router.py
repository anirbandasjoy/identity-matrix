"""
Media API routes.
Provides endpoints for avatar upload and management.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user, get_current_active_user
from app.models.user.user import User
from app.schemas.media.avatar_schema import (
    AvatarResponse,
    AvatarUploadResponse,
    AvatarUpdate,
    AvatarListResponse
)
from app.services.media.cloudinary_service import CloudinaryService
from app.services.user.profile_service import ProfileService
from app.repositories.media.avatar_repository import AvatarRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.utils.response import ApiResponse

router = APIRouter(prefix="/media", tags=["Media"])


@router.post("/avatars", response_model=AvatarUploadResponse, status_code=201)
async def upload_avatar(
    file: UploadFile = File(...),
    alt_text: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Upload an avatar image.

    - **file**: Image file (jpg, jpeg, png, webp)
    - **alt_text**: Optional accessibility text
    - **title**: Optional title/description

    Returns the avatar_id which can be linked to any entity (user profile, organization, etc.)
    """
    # Validate file type
    allowed_formats = ["jpg", "jpeg", "png", "webp"]
    file_ext = file.filename.split(".")[-1].lower() if file.filename else ""

    if file_ext not in allowed_formats:
        return ApiResponse.error(
            message=f"Invalid file format. Allowed: {', '.join(allowed_formats)}",
            status_code=400
        )

    # Validate file size (5MB default)
    from app.config.settings import settings
    max_size = settings.MAX_UPLOAD_SIZE

    file_content = await file.read()
    if len(file_content) > max_size:
        return ApiResponse.error(
            message=f"File too large. Maximum size: {max_size / (1024 * 1024)}MB",
            status_code=400
        )

    # Reset file pointer
    await file.seek(0)

    # Upload avatar
    avatar_service = CloudinaryService(
        avatar_repo=AvatarRepository(session),
        profile_repo=ProfileRepository(session)
    )

    avatar = await avatar_service.upload_avatar(
        file=file,
        uploaded_by=current_user.id,
        alt_text=alt_text,
        title=title
    )

    return AvatarUploadResponse(
        avatar_id=avatar.id,
        filename=avatar.filename,
        storage_path=avatar.storage_path,
        file_size=avatar.file_size,
        width=avatar.width,
        height=avatar.height,
        format=avatar.format,
        message="Avatar uploaded successfully"
    )


@router.get("/avatars/{avatar_id}", response_model=AvatarResponse)
async def get_avatar(
    avatar_id: UUID,
    session: AsyncSession = Depends(get_db)
):
    """
    Get avatar information by ID.

    Returns avatar metadata including dimensions, format, and URLs.
    """
    avatar_repo = AvatarRepository(session)
    avatar = await avatar_repo.get_by_id(avatar_id)

    if not avatar:
        return ApiResponse.error(
            message="Avatar not found",
            status_code=404
        )

    if not avatar.is_active:
        return ApiResponse.error(
            message="Avatar has been deleted",
            status_code=404
        )

    # Generate URL
    from app.config.settings import settings
    base_url = settings.STORAGE_BASE_URL or "/api/v1/media"

    return AvatarResponse(
        id=avatar.id,
        filename=avatar.filename,
        storage_path=avatar.storage_path,
        file_size=avatar.file_size,
        mime_type=avatar.mime_type,
        width=avatar.width,
        height=avatar.height,
        aspect_ratio=avatar.aspect_ratio,
        format=avatar.format,
        hash=avatar.hash,
        alt_text=avatar.alt_text,
        title=avatar.title,
        url=f"{base_url}/avatars/{avatar_id}/download",
        uploaded_by=avatar.uploaded_by,
        metadata=avatar.metadata,
        created_at=avatar.created_at,
        updated_at=avatar.updated_at
    )


@router.put("/avatars/{avatar_id}", response_model=AvatarResponse)
async def update_avatar(
    avatar_id: UUID,
    request: AvatarUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Update avatar metadata.

    - **alt_text**: Accessibility text
    - **title**: Title or description

    Only the uploader or admin can update avatar metadata.
    """
    avatar_repo = AvatarRepository(session)
    avatar = await avatar_repo.get_by_id(avatar_id)

    if not avatar:
        return ApiResponse.error(
            message="Avatar not found",
            status_code=404
        )

    # Check ownership
    if avatar.uploaded_by != current_user.id:
        return ApiResponse.error(
            message="You don't have permission to update this avatar",
            status_code=403
        )

    # Update metadata
    update_data = request.model_dump(exclude_unset=True)
    updated_avatar = await avatar_repo.update(avatar_id, update_data)

    from app.config.settings import settings
    base_url = settings.STORAGE_BASE_URL or "/api/v1/media"

    return AvatarResponse(
        id=updated_avatar.id,
        filename=updated_avatar.filename,
        storage_path=updated_avatar.storage_path,
        file_size=updated_avatar.file_size,
        mime_type=updated_avatar.mime_type,
        width=updated_avatar.width,
        height=updated_avatar.height,
        aspect_ratio=updated_avatar.aspect_ratio,
        format=updated_avatar.format,
        hash=updated_avatar.hash,
        alt_text=updated_avatar.alt_text,
        title=updated_avatar.title,
        url=f"{base_url}/avatars/{avatar_id}/download",
        uploaded_by=updated_avatar.uploaded_by,
        metadata=updated_avatar.metadata,
        created_at=updated_avatar.created_at,
        updated_at=updated_avatar.updated_at
    )


@router.delete("/avatars/{avatar_id}")
async def delete_avatar(
    avatar_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Soft delete an avatar.

    Marks the avatar as deleted but doesn't remove the file.
    The avatar will no longer be accessible via download endpoint.
    """
    avatar_repo = AvatarRepository(session)
    avatar = await avatar_repo.get_by_id(avatar_id)

    if not avatar:
        return ApiResponse.error(
            message="Avatar not found",
            status_code=404
        )

    # Check ownership
    if avatar.uploaded_by != current_user.id:
        return ApiResponse.error(
            message="You don't have permission to delete this avatar",
            status_code=403
        )

    await avatar_repo.soft_delete(avatar_id)

    return ApiResponse.success(
        message="Avatar deleted successfully"
    )


@router.get("/avatars/{avatar_id}/download")
async def download_avatar(
    avatar_id: UUID,
    session: AsyncSession = Depends(get_db)
):
    """
    Redirect to the avatar file.

    Returns a 307 redirect to the actual avatar file location.
    """
    avatar_repo = AvatarRepository(session)
    avatar = await avatar_repo.get_by_id(avatar_id)

    if not avatar or not avatar.is_active:
        raise HTTPException(status_code=404, detail="Avatar not found")

    # Redirect to storage path
    return RedirectResponse(url=avatar.storage_path, status_code=307)


@router.post("/avatars/{avatar_id}/set-profile", response_model=AvatarResponse)
async def set_avatar_for_profile(
    avatar_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Set avatar for current user's profile.

    Links the avatar to the current user's profile.
    The avatar must exist and be active.
    """
    avatar_repo = AvatarRepository(session)
    avatar = await avatar_repo.get_by_id(avatar_id)

    if not avatar or not avatar.is_active:
        return ApiResponse.error(
            message="Avatar not found",
            status_code=404
        )

    # Link to profile
    profile_service = ProfileService(session)
    await profile_service.link_avatar(current_user.id, avatar_id)

    # Fetch updated profile
    profile = await profile_service.get_user_profile(current_user.id)

    from app.config.settings import settings
    base_url = settings.STORAGE_BASE_URL or "/api/v1/media"

    return AvatarResponse(
        id=avatar.id,
        filename=avatar.filename,
        storage_path=avatar.storage_path,
        file_size=avatar.file_size,
        mime_type=avatar.mime_type,
        width=avatar.width,
        height=avatar.height,
        aspect_ratio=avatar.aspect_ratio,
        format=avatar.format,
        hash=avatar.hash,
        alt_text=avatar.alt_text,
        title=avatar.title,
        url=f"{base_url}/avatars/{avatar_id}/download",
        uploaded_by=avatar.uploaded_by,
        metadata=avatar.metadata,
        created_at=avatar.created_at,
        updated_at=avatar.updated_at
    )


@router.get("/avatars/my", response_model=AvatarListResponse)
async def get_my_avatars(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get all avatars uploaded by current user.

    Returns a list of all avatars uploaded by the authenticated user.
    """
    avatar_repo = AvatarRepository(session)
    avatars = await avatar_repo.get_user_avatars(current_user.id)

    from app.config.settings import settings
    base_url = settings.STORAGE_BASE_URL or "/api/v1/media"

    avatar_responses = []
    for avatar in avatars:
        avatar_responses.append(AvatarResponse(
            id=avatar.id,
            filename=avatar.filename,
            storage_path=avatar.storage_path,
            file_size=avatar.file_size,
            mime_type=avatar.mime_type,
            width=avatar.width,
            height=avatar.height,
            aspect_ratio=avatar.aspect_ratio,
            format=avatar.format,
            hash=avatar.hash,
            alt_text=avatar.alt_text,
            title=avatar.title,
            url=f"{base_url}/avatars/{avatar.id}/download",
            uploaded_by=avatar.uploaded_by,
            metadata=avatar.metadata,
            created_at=avatar.created_at,
            updated_at=avatar.updated_at
        ))

    return AvatarListResponse(
        data=avatar_responses,
        total=len(avatar_responses)
    )


__all__ = ["router"]
