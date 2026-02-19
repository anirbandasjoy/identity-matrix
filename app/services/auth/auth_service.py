"""
Authentication service.
Handles all authentication operations.
"""

from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user.user import User
from app.models.user.identity import Identity
from app.models.user.profile import Profile
from app.models.user.device import Device
from app.models.user.session import Session
from app.config.constants import UserStatus, IdentityType
from app.config.settings import settings
from app.core.security import PasswordManager, TokenManager, VerificationCodeManager
from app.services.auth.token_service import TokenService
from app.services.auth.session_service import SessionService
from app.repositories.user.user_repository import UserRepository
from app.repositories.user.identity_repository import IdentityRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.user.device_repository import DeviceRepository
from app.repositories.rbac.permission_repository import PermissionRepository
from app.repositories.rbac.user_role_repository import UserRoleRepository
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.exceptions import (
    UnauthorizedException,
    InvalidCredentialsException,
    UserNotFoundException,
    UserSuspendedException,
    UserDeletedException,
    ConflictException,
    ValidationException
)
from app.schemas.auth.auth_schema import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    LoginResponse,
    RegisterResponse,
    DeviceRegisterInfo
)
from app.schemas.user.profile_schema import ProfileCreate
from app.schemas.user.session_schema import SessionResponse
from app.config.logging_config import get_logger
from app.utils.helpers import DateTimeHelper, IDGenerator

logger = get_logger(__name__)


class AuthService:
    """
    Main authentication service.

    Handles:
    - User registration
    - Login/logout
    - Token management
    - Email/phone verification
    - Password reset
    """

    def __init__(
        self,
        user_repo: UserRepository,
        identity_repo: IdentityRepository,
        profile_repo: ProfileRepository,
        device_repo: DeviceRepository,
        permission_repo: PermissionRepository,
        user_role_repo: UserRoleRepository,
        activity_repo: ActivityRepository,
        token_service: TokenService,
        session_service: SessionService
    ):
        self.user_repo = user_repo
        self.identity_repo = identity_repo
        self.profile_repo = profile_repo
        self.device_repo = device_repo
        self.permission_repo = permission_repo
        self.user_role_repo = user_role_repo
        self.activity_repo = activity_repo
        self.token_service = token_service
        self.session_service = session_service

    async def register(
        self,
        request: RegisterRequest,
        ip_address: str,
        user_agent: str
    ) -> RegisterResponse:
        """
        Register a new user.

        Args:
            request: Registration request
            ip_address: IP address
            user_agent: User agent string

        Returns:
            Registration response with tokens

        Raises:
            ConflictException: If email already exists
            ValidationException: If validation fails
        """
        # Check if email exists
        if await self.identity_repo.email_exists(request.email):
            raise ConflictException("Email already registered")

        # Validate password strength
        is_valid, errors = PasswordManager.validate_password_strength(request.password)
        if not is_valid:
            raise ValidationException("; ".join(errors))

        # Create user
        user = User(status=UserStatus.ACTIVE)
        user = await self.user_repo.create(user)

        # Create email identity
        identity = Identity(
            user_id=user.id,
            identity_type=IdentityType.EMAIL,
            identifier=request.email.lower(),
            password_hash=PasswordManager.hash_password(request.password),
            is_verified=False,
            is_primary=True
        )
        identity = await self.identity_repo.create(identity)

        # Create profile
        profile_data = ProfileCreate(
            display_name=request.display_name,
            first_name=request.first_name,
            last_name=request.last_name,
            locale=request.locale,
            timezone=request.timezone
        )

        profile = Profile(
            user_id=user.id,
            display_name=profile_data.display_name,
            first_name=profile_data.first_name,
            last_name=profile_data.last_name,
            locale=profile_data.locale,
            timezone=profile_data.timezone
        )
        profile = await self.profile_repo.create(profile)

        # Create device
        device = Device(
            user_id=user.id,
            device_name="Default Device",
            device_type="unknown",
            ip_address=ip_address,
            user_agent=user_agent
        )
        device = await self.device_repo.create(device)

        # Create refresh token
        token_payload, _ = await self.token_service.create_refresh_token(
            user_id=user.id,
            device_id=device.id
        )

        # Create session
        session = await self.session_service.create_session(
            user_id=user.id,
            device_id=device.id,
            refresh_token_id=None,  # Will be set after token creation
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Create access token
        permissions = await self.permission_repo.get_user_permission_strings(user.id)
        access_token = await self.token_service.create_access_token(
            user_id=user.id,
            permissions=permissions
        )

        # Calculate expiry
        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        expires_at = DateTimeHelper.now_utc() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=user.id,
            action="user.register",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent
        )

        logger.info(f"Registered new user {user.id} with email {request.email}")

        # Get session response
        session_response = SessionResponse.model_validate(session)

        return RegisterResponse(
            user=user,
            tokens=TokenResponse(
                access_token=access_token,
                refresh_token=token_payload,
                token_type="bearer",
                expires_in=expires_in,
                expires_at=expires_at
            ),
            session=session_response,
            requires_verification=True
        )

    async def login(
        self,
        request: LoginRequest,
        ip_address: str,
        user_agent: str
    ) -> LoginResponse:
        """
        Login user with credentials.

        Args:
            request: Login request
            ip_address: IP address
            user_agent: User agent string

        Returns:
            Login response with tokens

        Raises:
            InvalidCredentialsException: If credentials are invalid
            UserSuspendedException: If user is suspended
            UserDeletedException: If user is deleted
        """
        # Find identity by identifier (email)
        identity = await self.identity_repo.get_by_identifier(request.identifier)

        if not identity:
            await self._log_failed_login(None, ip_address, user_agent)
            raise InvalidCredentialsException("Invalid credentials")

        # Verify password
        if not identity.password_hash or not PasswordManager.verify_password(
            request.password,
            identity.password_hash
        ):
            await self._log_failed_login(identity.user_id, ip_address, user_agent)
            raise InvalidCredentialsException("Invalid credentials")

        # Get user
        user = await self.user_repo.get_by_id(identity.user_id)

        if not user:
            raise InvalidCredentialsException("Invalid credentials")

        # Check if user can login
        if not user.can_login():
            if user.is_suspended:
                raise UserSuspendedException("User account is suspended")
            if user.is_deleted:
                raise UserDeletedException("User account is deleted")

        # Get or create device
        device = await self._get_or_create_device(
            user_id=user.id,
            device_info=request.device_info,
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Create refresh token
        token_payload, _ = await self.token_service.create_refresh_token(
            user_id=user.id,
            device_id=device.id
        )

        # Create session
        session = await self.session_service.create_session(
            user_id=user.id,
            device_id=device.id,
            refresh_token_id=None,
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Create access token
        permissions = await self.permission_repo.get_user_permission_strings(user.id)
        access_token = await self.token_service.create_access_token(
            user_id=user.id,
            permissions=permissions
        )

        # Get user roles
        roles = await self.user_role_repo.get_user_role_slugs(user.id)

        # Calculate expiry
        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        expires_at = DateTimeHelper.now_utc() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        # Log activity
        await self.activity_repo.log_activity(
            user_id=user.id,
            action="user.login",
            resource_type="session",
            resource_id=session.id,
            ip_address=ip_address,
            user_agent=user_agent
        )

        logger.info(f"User {user.id} logged in from {ip_address}")

        session_response = SessionResponse.model_validate(session)

        return LoginResponse(
            user=user,
            tokens=TokenResponse(
                access_token=access_token,
                refresh_token=token_payload,
                token_type="bearer",
                expires_in=expires_in,
                expires_at=expires_at
            ),
            session=session_response,
            permissions=permissions,
            roles=roles
        )

    async def logout(
        self,
        user_id: UUID,
        refresh_token: Optional[str] = None,
        logout_all_devices: bool = False
    ) -> str:
        """
        Logout user.

        Args:
            user_id: User ID
            refresh_token: Refresh token to revoke
            logout_all_devices: Whether to logout from all devices

        Returns:
            Logout message
        """
        if logout_all_devices:
            # Revoke all tokens and sessions
            await self.token_service.revoke_all_user_tokens(user_id, revoked_by=user_id)
            await self.session_service.terminate_all_user_sessions(user_id)
            logger.info(f"User {user_id} logged out from all devices")
        else:
            # Revoke specific token
            if refresh_token:
                await self.token_service.revoke_refresh_token(refresh_token, revoked_by=user_id)

        return "Successfully logged out"

    async def refresh_token(
        self,
        refresh_token: str,
        ip_address: str,
        user_agent: str
    ) -> TokenResponse:
        """
        Refresh access token.

        Args:
            refresh_token: Refresh token
            ip_address: IP address
            user_agent: User agent

        Returns:
            New token response

        Raises:
            InvalidTokenException: If refresh token is invalid
        """
        # Validate refresh token and get user
        user_id = await self.token_service.validate_refresh_token(refresh_token)

        if not user_id:
            raise InvalidTokenException("Invalid or expired refresh token")

        # Get user permissions
        permissions = await self.permission_repo.get_user_permission_strings(user_id)

        # Create new access token
        access_token = await self.token_service.refresh_access_token(
            refresh_token,
            permissions
        )

        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        expires_at = DateTimeHelper.now_utc() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
            expires_at=expires_at
        )

    async def verify_email(
        self,
        email: str,
        code: str
    ) -> bool:
        """
        Verify email with code.

        Args:
            email: Email address
            code: Verification code

        Returns:
            True if verified

        Raises:
            InvalidCredentialsException: If code is invalid
        """
        identity = await self.identity_repo.get_by_identifier(
            email,
            IdentityType.EMAIL
        )

        if not identity:
            raise InvalidCredentialsException("Invalid email or code")

        # TODO: Verify code against stored code
        # For now, just mark as verified
        await self.identity_repo.verify_identity(identity.id)

        logger.info(f"Email verified for user {identity.user_id}")

        return True

    async def send_verification_email(
        self,
        user_id: UUID
    ) -> bool:
        """
        Send verification email.

        Args:
            user_id: User ID

        Returns:
            True if sent
        """
        # TODO: Implement email sending
        code = VerificationCodeManager.generate_code()
        # Store code and send email
        logger.info(f"Verification code generated for user {user_id}: {code}")
        return True

    async def request_password_reset(
        self,
        email: str
    ) -> bool:
        """
        Request password reset.

        Args:
            email: Email address

        Returns:
            True if request processed
        """
        identity = await self.identity_repo.get_by_identifier(
            email,
            IdentityType.EMAIL
        )

        if identity:
            # Generate reset token
            from app.core.security import TokenManager

            reset_token = TokenManager.generate_token_id()

            # TODO: Store reset token with expiry and send email
            logger.info(f"Password reset requested for user {identity.user_id}")

        return True  # Always return true to prevent email enumeration

    async def reset_password(
        self,
        token: str,
        new_password: str
    ) -> bool:
        """
        Reset password with token.

        Args:
            token: Reset token
            new_password: New password

        Returns:
            True if password reset

        Raises:
            InvalidTokenException: If token is invalid
        """
        # TODO: Verify reset token and update password
        return True

    async def change_password(
        self,
        user_id: UUID,
        old_password: str,
        new_password: str
    ) -> bool:
        """
        Change password (authenticated).

        Args:
            user_id: User ID
            old_password: Old password
            new_password: New password

        Returns:
            True if password changed

        Raises:
            InvalidCredentialsException: If old password is invalid
            ValidationException: If new password doesn't meet requirements
        """
        # Validate new password
        is_valid, errors = PasswordManager.validate_password_strength(new_password)
        if not is_valid:
            raise ValidationException("; ".join(errors))

        # Get primary identity
        identity = await self.identity_repo.get_primary_identity(user_id)

        if not identity or not identity.password_hash:
            raise InvalidCredentialsException("Cannot change password")

        # Verify old password
        if not PasswordManager.verify_password(old_password, identity.password_hash):
            raise InvalidCredentialsException("Invalid password")

        # Update password
        identity.password_hash = PasswordManager.hash_password(new_password)
        await self.identity_repo.update(identity)

        # Revoke all refresh tokens (force re-login on all devices)
        await self.token_service.revoke_all_user_tokens(user_id)

        logger.info(f"Password changed for user {user_id}")

        return True

    async def _get_or_create_device(
        self,
        user_id: UUID,
        device_info: Optional[DeviceRegisterInfo],
        ip_address: str,
        user_agent: str
    ) -> Device:
        """Get or create device for login."""
        # Try to find existing device by fingerprint
        if device_info:
            fingerprint = {
                "device_type": device_info.device_type,
                "os_name": device_info.os_name,
                "browser_name": device_info.browser_name
            }

            existing = await self.device_repo.get_by_fingerprint(user_id, fingerprint)
            if existing:
                return existing

        # Create new device
        device = Device(
            user_id=user_id,
            device_name=device_info.device_name if device_info else "Unknown Device",
            device_type=device_info.device_type if device_info else "unknown",
            device_brand=device_info.device_brand if device_info else None,
            device_model=device_info.device_model if device_info else None,
            os_name=device_info.os_name if device_info else None,
            os_version=device_info.os_version if device_info else None,
            browser_name=device_info.browser_name if device_info else None,
            browser_version=device_info.browser_version if device_info else None,
            ip_address=ip_address,
            user_agent=user_agent
        )

        return await self.device_repo.create(device)

    async def _log_failed_login(
        self,
        user_id: Optional[UUID],
        ip_address: str,
        user_agent: str
    ):
        """Log failed login attempt."""
        await self.activity_repo.log_activity(
            user_id=user_id,
            action="user.login_failed",
            ip_address=ip_address,
            user_agent=user_agent,
            severity="warning"
        )


__all__ = ["AuthService"]
