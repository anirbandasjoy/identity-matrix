"""
Custom exceptions for the Auth2X application.
All custom exceptions inherit from Auth2XException.
"""

from typing import Any, Dict, Optional
from app.config.constants import ErrorCode


class Auth2XException(Exception):
    """
    Base exception for all Auth2X exceptions.
    """

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or ErrorCode.INTERNAL_ERROR
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for API response."""
        return {
            "error": self.message,
            "error_code": self.error_code,
            "status_code": self.status_code,
            **self.details
        }


# ========== Authentication Exceptions ==========

class AuthException(Auth2XException):
    """Base authentication exception."""

    def __init__(
        self,
        message: str = "Authentication failed",
        error_code: str = ErrorCode.AUTH_UNAUTHORIZED,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=401,
            error_code=error_code,
            details=details
        )


class UnauthorizedException(AuthException):
    """Raised when user is not authorized."""

    def __init__(self, message: str = "Unauthorized access"):
        super().__init__(
            message=message,
            error_code=ErrorCode.AUTH_UNAUTHORIZED
        )


class InvalidCredentialsException(AuthException):
    """Raised when credentials are invalid."""

    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(
            message=message,
            error_code=ErrorCode.AUTH_INVALID_CREDENTIALS
        )


class InvalidTokenException(AuthException):
    """Raised when token is invalid."""

    def __init__(self, message: str = "Invalid or expired token"):
        super().__init__(
            message=message,
            error_code=ErrorCode.AUTH_INVALID_TOKEN
        )


class ExpiredTokenException(AuthException):
    """Raised when token has expired."""

    def __init__(self, message: str = "Token has expired"):
        super().__init__(
            message=message,
            error_code=ErrorCode.AUTH_TOKEN_EXPIRED
        )


# ========== User Exceptions ==========

class UserException(Auth2XException):
    """Base user exception."""

    def __init__(
        self,
        message: str,
        error_code: str = ErrorCode.USER_NOT_FOUND,
        status_code: int = 400,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_code=error_code,
            details=details
        )


class UserNotFoundException(UserException):
    """Raised when user is not found."""

    def __init__(self, message: str = "User not found"):
        super().__init__(
            message=message,
            error_code=ErrorCode.USER_NOT_FOUND,
            status_code=404
        )


class UserExistsException(UserException):
    """Raised when user already exists."""

    def __init__(self, message: str = "User already exists"):
        super().__init__(
            message=message,
            error_code=ErrorCode.USER_EXISTS,
            status_code=409
        )


class EmailAlreadyExistsException(UserException):
    """Raised when email already exists."""

    def __init__(self, email: str):
        super().__init__(
            message=f"Email '{email}' already exists",
            error_code=ErrorCode.USER_EXISTS,
            status_code=409,
            details={"email": email}
        )


class UsernameAlreadyExistsException(UserException):
    """Raised when username already exists."""

    def __init__(self, username: str):
        super().__init__(
            message=f"Username '{username}' already exists",
            error_code=ErrorCode.USER_EXISTS,
            status_code=409,
            details={"username": username}
        )


class UserSuspendedException(UserException):
    """Raised when user account is suspended."""

    def __init__(self, message: str = "User account is suspended"):
        super().__init__(
            message=message,
            error_code=ErrorCode.USER_SUSPENDED,
            status_code=403
        )


class UserDeletedException(UserException):
    """Raised when user account is deleted."""

    def __init__(self, message: str = "User account is deleted"):
        super().__init__(
            message=message,
            error_code=ErrorCode.USER_DELETED,
            status_code=403
        )


# ========== Permission Exceptions ==========

class PermissionException(Auth2XException):
    """Base permission exception."""

    def __init__(
        self,
        message: str = "Permission denied",
        error_code: str = ErrorCode.PERMISSION_DENIED,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=403,
            error_code=error_code,
            details=details
        )


class ForbiddenException(PermissionException):
    """Raised when access is forbidden."""

    def __init__(self, message: str = "Access forbidden"):
        super().__init__(
            message=message,
            error_code=ErrorCode.PERMISSION_DENIED
        )


class InsufficientPermissionsException(PermissionException):
    """Raised when user lacks required permissions."""

    def __init__(
        self,
        required_permissions: list,
        user_permissions: list = None
    ):
        super().__init__(
            message="Insufficient permissions",
            error_code=ErrorCode.PERMISSION_INSUFFICIENT,
            details={
                "required": required_permissions,
                "user_permissions": user_permissions or []
            }
        )


# ========== Validation Exceptions ==========

class ValidationException(Auth2XException):
    """Base validation exception."""

    def __init__(
        self,
        message: str = "Validation failed",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=422,
            error_code=ErrorCode.VALIDATION_ERROR,
            details=details
        )


class EmailValidationException(ValidationException):
    """Raised when email validation fails."""

    def __init__(self, email: str):
        super().__init__(
            message=f"Invalid email format: {email}",
            error_code=ErrorCode.VALIDATION_EMAIL,
            details={"email": email}
        )


class PasswordValidationException(ValidationException):
    """Raised when password validation fails."""

    def __init__(self, message: str = "Password does not meet requirements"):
        super().__init__(
            message=message,
            error_code=ErrorCode.VALIDATION_PASSWORD
        )


class PhoneValidationException(ValidationException):
    """Raised when phone validation fails."""

    def __init__(self, phone: str):
        super().__init__(
            message=f"Invalid phone format: {phone}",
            error_code=ErrorCode.VALIDATION_PHONE,
            details={"phone": phone}
        )


class InvalidVerificationCodeException(ValidationException):
    """Raised when verification code is invalid."""

    def __init__(self, message: str = "Invalid verification code"):
        super().__init__(message=message)


# ========== Resource Exceptions ==========

class ResourceException(Auth2XException):
    """Base resource exception."""

    def __init__(
        self,
        message: str,
        error_code: str = ErrorCode.RESOURCE_NOT_FOUND,
        status_code: int = 404,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=status_code,
            error_code=error_code,
            details=details
        )


class NotFoundException(ResourceException):
    """Raised when resource is not found."""

    def __init__(self, resource: str = "Resource"):
        super().__init__(
            message=f"{resource} not found",
            error_code=ErrorCode.RESOURCE_NOT_FOUND
        )


class ConflictException(ResourceException):
    """Raised when resource conflict occurs."""

    def __init__(self, message: str = "Resource conflict"):
        super().__init__(
            message=message,
            error_code=ErrorCode.RESOURCE_CONFLICT,
            status_code=409
        )


class ResourceLockedException(ResourceException):
    """Raised when resource is locked."""

    def __init__(self, message: str = "Resource is locked"):
        super().__init__(
            message=message,
            error_code=ErrorCode.RESOURCE_LOCKED,
            status_code=423
        )


# ========== Rate Limiting ==========

class RateLimitException(Auth2XException):
    """Raised when rate limit is exceeded."""

    def __init__(
        self,
        limit: int,
        reset_time: int,
        message: str = "Rate limit exceeded"
    ):
        super().__init__(
            message=message,
            status_code=429,
            error_code=ErrorCode.RATE_LIMITED,
            details={
                "limit": limit,
                "reset_time": reset_time
            }
        )


# ========== Service Exceptions ==========

class DatabaseException(Auth2XException):
    """Raised when database operation fails."""

    def __init__(self, message: str = "Database error"):
        super().__init__(
            message=message,
            error_code=ErrorCode.DATABASE_ERROR
        )


class CacheException(Auth2XException):
    """Raised when cache operation fails."""

    def __init__(self, message: str = "Cache error"):
        super().__init__(
            message=message,
            error_code=ErrorCode.CACHE_ERROR
        )


__all__ = [
    "Auth2XException",
    "AuthException",
    "UnauthorizedException",
    "InvalidCredentialsException",
    "InvalidTokenException",
    "ExpiredTokenException",
    "UserException",
    "UserNotFoundException",
    "UserExistsException",
    "EmailAlreadyExistsException",
    "UsernameAlreadyExistsException",
    "UserSuspendedException",
    "UserDeletedException",
    "PermissionException",
    "ForbiddenException",
    "InsufficientPermissionsException",
    "ValidationException",
    "EmailValidationException",
    "PasswordValidationException",
    "PhoneValidationException",
    "InvalidVerificationCodeException",
    "ResourceException",
    "NotFoundException",
    "ConflictException",
    "ResourceLockedException",
    "RateLimitException",
    "DatabaseException",
    "CacheException",
]
