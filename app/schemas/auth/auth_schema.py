"""
Authentication schemas.
Request and response models for authentication operations.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.config.constants import IdentityType


# ========== Auth Request Schemas ==========

class RegisterRequest(BaseModel):
    """User registration request."""
    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=8, max_length=100, description="Password")
    display_name: str = Field(..., min_length=1, max_length=100, description="Display name")
    first_name: Optional[str] = Field(default=None, max_length=100, description="First name")
    last_name: Optional[str] = Field(default=None, max_length=100, description="Last name")
    locale: str = Field(default="en-US", description="Locale preference")
    timezone: str = Field(default="UTC", description="Timezone preference")

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password strength."""
        from app.core.security import PasswordManager
        is_valid, errors = PasswordManager.validate_password_strength(v)
        if not is_valid:
            raise ValueError("; ".join(errors))
        return v


class LoginRequest(BaseModel):
    """User login request."""
    identifier: str = Field(..., min_length=1, description="Email, phone, or username")
    password: str = Field(..., min_length=1, description="Password")
    device_info: Optional["DeviceRegisterInfo"] = Field(default=None, description="Device information")


class DeviceRegisterInfo(BaseModel):
    """Device registration info for login."""
    device_name: Optional[str] = Field(default=None, description="Device name")
    device_type: Optional[str] = Field(default=None, description="Device type")
    os_name: Optional[str] = Field(default=None, description="OS name")
    os_version: Optional[str] = Field(default=None, description="OS version")
    browser_name: Optional[str] = Field(default=None, description="Browser name")
    browser_version: Optional[str] = Field(default=None, description="Browser version")


class LogoutRequest(BaseModel):
    """Logout request."""
    logout_all_devices: bool = Field(default=False, description="Logout from all devices")
    refresh_token: Optional[str] = Field(default=None, description="Refresh token to revoke")


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""
    refresh_token: str = Field(..., description="Refresh token")


class VerifyEmailRequest(BaseModel):
    """Email verification request."""
    email: EmailStr = Field(..., description="Email to verify")
    code: str = Field(..., min_length=4, max_length=10, description="Verification code")


class VerifyPhoneRequest(BaseModel):
    """Phone verification request."""
    phone: str = Field(..., min_length=10, max_length=20, description="Phone to verify")
    code: str = Field(..., min_length=4, max_length=10, description="Verification code")


class ResendVerificationRequest(BaseModel):
    """Resend verification code request."""
    identity_type: IdentityType = Field(..., description="Type of identity")
    identifier: str = Field(..., description="Email or phone number")


class PasswordResetRequest(BaseModel):
    """Password reset request."""
    email: EmailStr = Field(..., description="Email address")


class PasswordResetComplete(BaseModel):
    """Complete password reset request."""
    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=8, max_length=100, description="New password")

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password strength."""
        from app.core.security import PasswordManager
        is_valid, errors = PasswordManager.validate_password_strength(v)
        if not is_valid:
            raise ValueError("; ".join(errors))
        return v


class PasswordChangeRequest(BaseModel):
    """Password change request (authenticated)."""
    old_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=8, max_length=100, description="New password")

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password strength."""
        from app.core.security import PasswordManager
        is_valid, errors = PasswordManager.validate_password_strength(v)
        if not is_valid:
            raise ValueError("; ".join(errors))
        return v


# ========== Auth Response Schemas ==========

class TokenResponse(BaseModel):
    """Token response."""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="Refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiration in seconds")
    expires_at: datetime = Field(..., description="Token expiration timestamp")


class LoginResponse(BaseModel):
    """Login response."""
    user: "UserResponse" = Field(..., description="User information")
    tokens: TokenResponse = Field(..., description="Authentication tokens")
    session: "SessionResponse" = Field(..., description="Session information")
    permissions: List[str] = Field(default_factory=list, description="User permissions")
    roles: List[str] = Field(default_factory=list, description="User roles")


class RegisterResponse(BaseModel):
    """Registration response."""
    user: "UserResponse" = Field(..., description="Created user")
    tokens: TokenResponse = Field(..., description="Authentication tokens")
    session: "SessionResponse" = Field(..., description="Session information")
    requires_verification: bool = Field(default=True, description="Whether verification is required")


class LogoutResponse(BaseModel):
    """Logout response."""
    message: str = Field(default="Successfully logged out")
    logged_out_at: datetime = Field(default_factory=datetime.utcnow, description="Logout timestamp")


class RefreshTokenResponse(BaseModel):
    """Refresh token response."""
    access_token: str = Field(..., description="New access token")
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., description="Expiration in seconds")
    expires_at: datetime = Field(..., description="Expiration timestamp")


class VerificationResponse(BaseModel):
    """Verification response."""
    message: str = Field(..., description="Verification message")
    verified: bool = Field(..., description="Whether verification was successful")
    identity_type: IdentityType = Field(..., description="Type of identity verified")


class VerificationCodeResponse(BaseModel):
    """Verification code sent response."""
    message: str = Field(..., description="Message")
    expires_in_minutes: int = Field(..., description="Code expiration in minutes")
    identity_type: IdentityType = Field(..., description="Type of identity")


# ========== OAuth Schemas ==========

class OAuthLoginRequest(BaseModel):
    """OAuth login request."""
    provider: str = Field(..., description="OAuth provider (google/github)")
    code: str = Field(..., description="OAuth authorization code")
    redirect_uri: str = Field(..., description="OAuth redirect URI")
    device_info: Optional["DeviceRegisterInfo"] = Field(default=None)


class OAuthTokenResponse(BaseModel):
    """OAuth token response (internal)."""
    access_token: str = Field(..., description="OAuth access token")
    refresh_token: Optional[str] = Field(default=None, description="OAuth refresh token")
    expires_in: int = Field(default=3600, description="Token expiration")
    token_type: str = Field(default="Bearer")


class OAuthUserInfo(BaseModel):
    """OAuth user info (internal)."""
    provider: str = Field(..., description="OAuth provider")
    provider_user_id: str = Field(..., description="User ID from provider")
    email: Optional[EmailStr] = Field(default=None, description="User email")
    email_verified: bool = Field(default=False, description="Whether email is verified")
    name: Optional[str] = Field(default=None, description="Full name")
    given_name: Optional[str] = Field(default=None, description="First name")
    family_name: Optional[str] = Field(default=None, description="Last name")
    picture: Optional[str] = Field(default=None, description="Profile picture URL")
    locale: Optional[str] = Field(default=None, description="User locale")


class OAuthLinkRequest(BaseModel):
    """Link OAuth account request."""
    provider: str = Field(..., description="OAuth provider")
    code: str = Field(..., description="OAuth authorization code")
    redirect_uri: str = Field(..., description="OAuth redirect URI")


# Forward references
from app.schemas.user.user_schema import UserResponse
from app.schemas.user.session_schema import SessionResponse

LoginResponse.model_rebuild()
RegisterResponse.model_rebuild()


__all__ = [
    "RegisterRequest",
    "LoginRequest",
    "LogoutRequest",
    "RefreshTokenRequest",
    "VerifyEmailRequest",
    "VerifyPhoneRequest",
    "ResendVerificationRequest",
    "PasswordResetRequest",
    "PasswordResetComplete",
    "PasswordChangeRequest",
    "TokenResponse",
    "LoginResponse",
    "RegisterResponse",
    "LogoutResponse",
    "RefreshTokenResponse",
    "VerificationResponse",
    "VerificationCodeResponse",
    "OAuthLoginRequest",
    "OAuthTokenResponse",
    "OAuthUserInfo",
    "OAuthLinkRequest",
    "DeviceRegisterInfo",
]
