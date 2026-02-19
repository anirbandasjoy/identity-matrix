"""
User API routes.
Provides endpoints for user profile and account management.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_db,
    get_current_user,
    get_current_active_user,
    paginate,
    PaginationParams
)
from app.models.user.user import User
from app.schemas.user.user_schema import (
    UserResponse
)
from app.schemas.user.identity_schema import (
    IdentityResponse,
    IdentityCreate
)
from app.schemas.user.profile_schema import (
    ProfileResponse,
    ProfilePartialUpdate
)
from app.schemas.user.session_schema import SessionResponse
from app.schemas.user.device_schema import DeviceResponse, DeviceTrustUpdate
from app.schemas.activity.activity_schema import ActivityResponse, ActivityListResponse
from app.services.user.user_service import UserService
from app.services.user.identity_service import IdentityService
from app.services.user.profile_service import ProfileService
from app.services.auth.session_service import SessionService
from app.repositories.user.session_repository import SessionRepository
from app.repositories.user.device_repository import DeviceRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.response import ApiResponse

router = APIRouter(prefix="/users", tags=["Users"])


# ========== Current User Endpoints ==========
@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user information.

    Returns the current authenticated user's profile, identities, and roles.
    """
    return ApiResponse.success(
        data=current_user,
        message="User retrieved successfully"
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    request: ProfilePartialUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Update current user profile.

    - **display_name**: New display name
    - **first_name**: First name
    - **last_name**: Last name
    - **bio**: User biography
    - **locale**: User locale (e.g., en-US)
    - **timezone**: User timezone (e.g., America/New_York)
    """
    user_service = UserService(session)
    profile_service = ProfileService(session)

    # Update profile
    await profile_service.update_profile(
        user_id=current_user.id,
        profile_data=request.model_dump(exclude_unset=True)
    )

    # Fetch updated user
    updated_user = await user_service.get_by_id(current_user.id)

    return ApiResponse.success(
        data=updated_user,
        message="Profile updated successfully"
    )


@router.delete("/me")
async def delete_account(
    confirm: bool = Query(False, description="Must be true to confirm deletion"),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Request account deletion.

    - **confirm**: Must be true to confirm deletion
    """
    if not confirm:
        return ApiResponse.error(
            message="You must confirm deletion by setting confirm=true",
            status_code=400
        )

    user_service = UserService(session)
    await user_service.soft_delete_user(
        user_id=current_user.id,
        deleted_by=current_user.id
    )

    return ApiResponse.success(
        message="Account deletion requested. Your account will be permanently deleted after 30 days."
    )


# ========== Identity Endpoints ==========
@router.get("/me/identities", response_model=list[IdentityResponse])
async def get_my_identities(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get all identities for current user.

    Returns all login methods (email, phone, username, OAuth) linked to the account.
    """
    identity_service = IdentityService(session)
    identities = await identity_service.get_user_identities(current_user.id)

    return ApiResponse.success(
        data=identities,
        message="Identities retrieved successfully"
    )


@router.post("/me/identities", response_model=IdentityResponse)
async def add_identity(
    request: IdentityCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Add a new identity to current user.

    - **identity_type**: Type of identity (EMAIL, PHONE, USERNAME)
    - **identifier**: The identity value (email address, phone number, or username)
    - **password**: Password for email/username identities

    Note: OAuth identities are added automatically during OAuth login.
    """
    identity_service = IdentityService(session)

    if request.identity_type.value == "EMAIL":
        identity = await identity_service.add_email_identity(
            user_id=current_user.id,
            email=request.identifier,
            password=request.password
        )
    elif request.identity_type.value == "PHONE":
        identity = await identity_service.add_phone_identity(
            user_id=current_user.id,
            phone=request.identifier
        )
    elif request.identity_type.value == "USERNAME":
        identity = await identity_service.add_username_identity(
            user_id=current_user.id,
            username=request.identifier,
            password=request.password
        )
    else:
        return ApiResponse.error(
            message="OAuth identities cannot be added manually",
            status_code=400
        )

    return ApiResponse.success(
        data=identity,
        message="Identity added successfully"
    )


@router.delete("/me/identities/{identity_id}")
async def remove_identity(
    identity_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Remove an identity from current user.

    Cannot remove the primary identity. Set another identity as primary first.
    """
    identity_service = IdentityService(session)
    await identity_service.remove_identity(current_user.id, identity_id)

    return ApiResponse.success(
        message="Identity removed successfully"
    )


@router.put("/me/identities/{identity_id}/primary", response_model=IdentityResponse)
async def set_primary_identity(
    identity_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Set an identity as primary.

    The primary identity is used for account communications and is the default login method.
    """
    identity_service = IdentityService(session)
    identity = await identity_service.set_primary_identity(current_user.id, identity_id)

    return ApiResponse.success(
        data=identity,
        message="Primary identity updated successfully"
    )


# ========== Profile Endpoints ==========
@router.get("/me/profile", response_model=ProfileResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get current user's profile.

    Returns detailed profile information including avatar, preferences, and metadata.
    """
    profile_service = ProfileService(session)
    profile = await profile_service.get_user_profile(current_user.id)

    return ApiResponse.success(
        data=profile,
        message="Profile retrieved successfully"
    )


@router.put("/me/profile", response_model=ProfileResponse)
async def update_my_profile(
    request: ProfilePartialUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Update current user's profile.

    - **display_name**: Display name
    - **first_name**: First name
    - **last_name**: Last name
    - **bio**: Biography
    - **avatar_id**: Avatar ID to link
    - **locale**: Locale preference
    - **timezone**: Timezone preference
    - **language**: Language preference
    - **metadata**: Additional metadata (JSON)
    """
    profile_service = ProfileService(session)
    profile = await profile_service.update_profile(
        user_id=current_user.id,
        profile_data=request.model_dump(exclude_unset=True)
    )

    return ApiResponse.success(
        data=profile,
        message="Profile updated successfully"
    )


# ========== Session Endpoints ==========
@router.get("/me/sessions", response_model=list[SessionResponse])
async def get_my_sessions(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get all active sessions for current user.

    Returns all devices and sessions where the user is currently logged in.
    """
    session_repo = SessionRepository(session)
    sessions = await session_repo.get_user_sessions(current_user.id)

    return ApiResponse.success(
        data=sessions,
        message="Sessions retrieved successfully"
    )


@router.delete("/me/sessions/{session_id}")
async def terminate_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Terminate a specific session.

    Logs out the user from the specified device/session.
    """
    session_service = SessionService(
        session_repo=SessionRepository(session),
        refresh_token_repo=None,  # Not needed for termination
        device_repo=DeviceRepository(session)
    )
    await session_service.terminate_session(session_id)

    return ApiResponse.success(
        message="Session terminated successfully"
    )


@router.delete("/me/sessions")
async def terminate_all_other_sessions(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Terminate all other sessions except the current one.

    Logs out the user from all other devices.
    """
    session_service = SessionService(
        session_repo=SessionRepository(session),
        refresh_token_repo=None,
        device_repo=DeviceRepository(session)
    )
    await session_service.terminate_all_sessions(current_user.id)

    return ApiResponse.success(
        message="All other sessions terminated successfully"
    )


# ========== Device Endpoints ==========
@router.get("/me/devices", response_model=list[DeviceResponse])
async def get_my_devices(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get all devices for current user.

    Returns all devices that have been used to log in to the account.
    """
    device_repo = DeviceRepository(session)
    devices = await device_repo.get_user_devices(current_user.id)

    return ApiResponse.success(
        data=devices,
        message="Devices retrieved successfully"
    )


@router.delete("/me/devices/{device_id}")
async def revoke_device(
    device_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Revoke a device.

    Removes the device from the account and terminates all associated sessions.
    """
    device_repo = DeviceRepository(session)
    await device_repo.revoke_device(current_user.id, device_id)

    return ApiResponse.success(
        message="Device revoked successfully"
    )


@router.put("/me/devices/{device_id}/trust", response_model=DeviceResponse)
async def trust_device(
    device_id: UUID,
    request: DeviceTrustUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Mark a device as trusted.

    Trusted devices may skip certain security checks (e.g., 2FA).
    - **is_trusted**: Whether to mark as trusted
    """
    device_repo = DeviceRepository(session)
    device = await device_repo.mark_trusted(
        user_id=current_user.id,
        device_id=device_id,
        is_trusted=request.is_trusted
    )

    return ApiResponse.success(
        data=device,
        message="Device trust status updated successfully"
    )


# ========== Activity Endpoints ==========
@router.get("/me/activities", response_model=ActivityListResponse)
async def get_my_activities(
    current_user: User = Depends(get_current_active_user),
    pagination: PaginationParams = Depends(paginate),
    action: Optional[str] = Query(None, description="Filter by action type"),
    session: AsyncSession = Depends(get_db)
):
    """
    Get activity log for current user.

    Returns a paginated list of activities performed by the user.
    """
    activity_repo = ActivityRepository(session)

    filters = {"user_id": current_user.id}
    if action:
        filters["action"] = action

    activities, total = await activity_repo.get_user_activities(
        user_id=current_user.id,
        offset=pagination.offset,
        limit=pagination.limit
    )

    return ActivityListResponse(
        data=activities,
        pagination={
            "total": total,
            "offset": pagination.offset,
            "limit": pagination.limit
        }
    )


__all__ = ["router"]
