"""
Core security utilities.
Password hashing, JWT token management, and security helpers.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config.settings import settings
from app.config.logging_config import get_logger

logger = get_logger(__name__)


# ========== Password Hashing ==========
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12
)


class PasswordManager:
    """Password hashing and validation manager."""

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.

        Args:
            plain_password: Plain text password
            hashed_password: Hashed password

        Returns:
            True if password matches
        """
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    @staticmethod
    def validate_password_strength(password: str) -> tuple[bool, List[str]]:
        """
        Validate password strength against requirements.

        Args:
            password: Password to validate

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        # Check length
        if len(password) < settings.PASSWORD_MIN_LENGTH:
            errors.append(
                f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long"
            )

        # Check uppercase
        if settings.PASSWORD_REQUIRE_UPPERCASE and not any(c.isupper() for c in password):
            errors.append("Password must contain at least one uppercase letter")

        # Check lowercase
        if settings.PASSWORD_REQUIRE_LOWERCASE and not any(c.islower() for c in password):
            errors.append("Password must contain at least one lowercase letter")

        # Check number
        if settings.PASSWORD_REQUIRE_NUMBER and not any(c.isdigit() for c in password):
            errors.append("Password must contain at least one number")

        # Check special character
        if settings.PASSWORD_REQUIRE_SPECIAL:
            if not any(c in settings.PASSWORD_SPECIAL_CHARS for c in password):
                errors.append(
                    f"Password must contain at least one special character ({settings.PASSWORD_SPECIAL_CHARS})"
                )

        return (len(errors) == 0, errors)


# ========== JWT Token Management ==========
class TokenManager:
    """JWT token creation and validation manager."""

    @staticmethod
    def create_access_token(
        user_id: UUID,
        permissions: List[str],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT access token.

        Args:
            user_id: User ID
            permissions: List of user permissions
            expires_delta: Optional expiration time

        Returns:
            Encoded JWT token
        """
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )

        to_encode = {
            "sub": str(user_id),
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access",
            "permissions": permissions
        }

        encoded_jwt = jwt.encode(
            to_encode,
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )

        logger.debug(f"Created access token for user {user_id}")
        return encoded_jwt

    @staticmethod
    def create_refresh_token(
        user_id: UUID,
        device_id: UUID,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a refresh token payload (will be hashed and stored in DB).

        Args:
            user_id: User ID
            device_id: Device ID
            expires_delta: Optional expiration time

        Returns:
            Refresh token payload (as string - will be hashed before storing)
        """
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )

        payload = {
            "sub": str(user_id),
            "device_id": str(device_id),
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        }

        # Return as string - will be hashed before storing
        import json
        return json.dumps(payload)

    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """
        Decode and validate a JWT token.

        Args:
            token: JWT token

        Returns:
            Token payload

        Raises:
            JWTError: If token is invalid
        """
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
            return payload
        except JWTError as e:
            logger.warning(f"Token decode error: {e}")
            raise

    @staticmethod
    def hash_refresh_token(token_payload: str) -> str:
        """
        Hash a refresh token for storage.

        Args:
            token_payload: Refresh token payload

        Returns:
            Hashed token
        """
        import hashlib
        return hashlib.sha256(token_payload.encode()).hexdigest()

    @staticmethod
    def generate_token_id() -> str:
        """
        Generate a unique token ID (jti).

        Returns:
            Token ID
        """
        import secrets
        return secrets.token_urlsafe(32)

    @staticmethod
    def extract_user_id(token: str) -> UUID:
        """
        Extract user ID from token.

        Args:
            token: JWT token

        Returns:
            User ID

        Raises:
            JWTError: If token is invalid
        """
        payload = TokenManager.decode_token(token)
        return UUID(payload["sub"])


# ========== Verification Code Generator ==========
class VerificationCodeManager:
    """Verification code generation and validation."""

    @staticmethod
    def generate_code(length: int = 6) -> str:
        """
        Generate a numeric verification code.

        Args:
            length: Code length

        Returns:
            Verification code
        """
        import secrets
        return "".join(secrets.choice("0123456789") for _ in range(length))

    @staticmethod
    def generate_expiration(minutes: int = None) -> datetime:
        """
        Generate expiration timestamp.

        Args:
            minutes: Minutes until expiration

        Returns:
            Expiration datetime
        """
        if minutes is None:
            minutes = settings.VERIFICATION_CODE_EXPIRE_MINUTES
        return datetime.utcnow() + timedelta(minutes=minutes)


__all__ = [
    "PasswordManager",
    "TokenManager",
    "VerificationCodeManager"
]
