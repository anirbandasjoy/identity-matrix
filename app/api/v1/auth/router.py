"""
Authentication API routes.
Provides endpoints for user authentication.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_db,
    security,
    get_current_user,
    get_client_ip,
    get_user_agent
)
from app.models.user.user import User
from app.schemas.auth.auth_schema import (
    RegisterRequest,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
    LoginResponse,
    RegisterResponse,
    LogoutResponse,
    RefreshTokenResponse,
    VerifyEmailRequest,
    VerifyPhoneRequest,
    ResendVerificationRequest,
    VerificationResponse,
    VerificationCodeResponse,
    PasswordResetRequest,
    PasswordResetComplete,
    PasswordChangeRequest,
    OAuthLoginRequest,
    DeviceRegisterInfo
)
from app.services.auth.auth_service import AuthService
from app.services.auth.oauth_service import OAuthService
from app.services.auth.token_service import TokenService
from app.services.auth.session_service import SessionService
from app.repositories.user.user_repository import UserRepository
from app.repositories.user.identity_repository import IdentityRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.user.device_repository import DeviceRepository
from app.repositories.user.session_repository import SessionRepository
from app.repositories.user.refresh_token_repository import RefreshTokenRepository
from app.repositories.rbac.permission_repository import PermissionRepository
from app.repositories.rbac.user_role_repository import UserRoleRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.response import ApiResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=RegisterResponse)
async def register(
    request: RegisterRequest,
    session: AsyncSession = Depends(get_db),
    ip_address: str = Depends(get_client_ip),
    user_agent: str = Depends(get_user_agent)
):
    """
    Register a new user.

    - **email**: User's email address
    - **password**: User's password (min 8 characters)
    - **display_name**: Display name for the user
    """
    # Initialize repositories
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)

    # Initialize services
    from app.services.auth.token_service import TokenService
    from app.services.auth.session_service import SessionService

    token_service = TokenService(
        refresh_token_repo=RefreshTokenRepository(session),
        session_repo=SessionRepository(session)
    )

    session_service = SessionService(
        session_repo=SessionRepository(session),
        refresh_token_repo=RefreshTokenRepository(session),
        device_repo=device_repo
    )

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    result = await auth_service.register(request, ip_address, user_agent)

    return RegisterResponse(
        user=result.user,
        tokens=result.tokens,
        session=result.session,
        requires_verification=result.requires_verification
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_db),
    ip_address: str = Depends(get_client_ip),
    user_agent: str = Depends(get_user_agent)
):
    """
    Login with email/username and password.

    - **identifier**: Email, phone, or username
    - **password**: User's password
    """
    # Initialize repositories and services
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    result = await auth_service.login(request, ip_address, user_agent)

    return result


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    request: LogoutRequest,
    token: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_db)
):
    """
    Logout and invalidate tokens.

    - **logout_all_devices**: Whether to logout from all devices
    - **refresh_token**: Optional refresh token to revoke
    """
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    # Get user ID from token
    user_id = token_service.extract_user_id(token.credentials)

    message = await auth_service.logout(
        user_id=user_id,
        refresh_token=request.refresh_token,
        logout_all_devices=request.logout_all_devices
    )

    return LogoutResponse(message=message)


@router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    session: AsyncSession = Depends(get_db),
    ip_address: str = Depends(get_client_ip),
    user_agent: str = Depends(get_user_agent)
):
    """
    Refresh access token using refresh token.

    - **refresh_token**: Valid refresh token
    """
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)

    result = await token_service.refresh_token(
        refresh_token=request.refresh_token,
        ip_address=ip_address,
        user_agent=user_agent
    )

    return result


@router.post("/verify/email", response_model=VerificationResponse)
async def verify_email(
    request: VerifyEmailRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Verify email address with code.

    - **email**: Email address to verify
    - **code**: Verification code
    """
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    await auth_service.verify_email(request.email, request.code)

    return VerificationResponse(
        message="Email verified successfully",
        verified=True,
        identity_type="email"
    )


@router.post("/verify/resend", response_model=VerificationCodeResponse)
async def resend_verification(
    request: ResendVerificationRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Resend verification code.

    - **identity_type**: Type of identity (email/phone)
    - **identifier**: Email or phone number
    """
    from app.config.settings import settings

    return VerificationCodeResponse(
        message="Verification code sent",
        expires_in_minutes=settings.VERIFICATION_CODE_EXPIRE_MINUTES,
        identity_type=request.identity_type.value
    )


@router.post("/password/reset/request")
async def request_password_reset(
    request: PasswordResetRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Request password reset.

    - **email**: Email address
    """
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    await auth_service.request_password_reset(request.email)

    return ApiResponse.success(
        message="If email exists, password reset link has been sent"
    )


@router.post("/password/reset/complete")
async def complete_password_reset(
    request: PasswordResetComplete,
    session: AsyncSession = Depends(get_db)
):
    """
    Complete password reset with token.

    - **token**: Password reset token
    - **new_password**: New password
    """
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    await auth_service.reset_password(request.token, request.new_password)

    return ApiResponse.success(
        message="Password reset successfully"
    )


@router.post("/password/change")
async def change_password(
    request: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Change password (requires authentication).

    - **old_password**: Current password
    - **new_password**: New password
    """
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    permission_repo = PermissionRepository(session)
    user_role_repo = UserRoleRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    auth_service = AuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        permission_repo=permission_repo,
        user_role_repo=user_role_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    await auth_service.change_password(
        user_id=current_user.id,
        old_password=request.old_password,
        new_password=request.new_password
    )

    return ApiResponse.success(
        message="Password changed successfully"
    )


@router.post("/oauth/{provider}")
async def oauth_login(
    provider: str,
    request: OAuthLoginRequest,
    session: AsyncSession = Depends(get_db),
    ip_address: str = Depends(get_client_ip),
    user_agent: str = Depends(get_user_agent)
):
    """
    OAuth login with Google or GitHub.

    - **provider**: OAuth provider (google/github)
    - **code**: Authorization code
    - **redirect_uri**: OAuth redirect URI
    """
    user_repo = UserRepository(session)
    identity_repo = IdentityRepository(session)
    profile_repo = ProfileRepository(session)
    device_repo = DeviceRepository(session)
    activity_repo = ActivityRepository(session)
    refresh_token_repo = RefreshTokenRepository(session)
    session_repo = SessionRepository(session)

    token_service = TokenService(refresh_token_repo, session_repo)
    session_service = SessionService(session_repo, refresh_token_repo, device_repo)

    oauth_service = OAuthService(
        user_repo=user_repo,
        identity_repo=identity_repo,
        profile_repo=profile_repo,
        device_repo=device_repo,
        activity_repo=activity_repo,
        token_service=token_service,
        session_service=session_service
    )

    result = await oauth_service.oauth_login(
        provider=provider,
        code=request.code,
        redirect_uri=request.redirect_uri,
        device_info=request.device_info,
        ip_address=ip_address,
        user_agent=user_agent
    )

    return ApiResponse.success(
        data={
            "user": result["user"],
            "access_token": result["access_token"],
            "refresh_token": result["refresh_token"],
            "permissions": result["permissions"]
        },
        message=f"Logged in via {provider}"
    )


__all__ = ["router"]
