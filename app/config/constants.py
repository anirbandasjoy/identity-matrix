"""
Application constants.
All magic numbers and static values are defined here.
"""

from enum import Enum
from typing import List


# ========== User Status ==========
class UserStatus(str, Enum):
    """User status enumeration."""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    SOFT_DELETED = "soft_deleted"
    TERMINATED = "terminated"


# ========== Identity Types ==========
class IdentityType(str, Enum):
    """Identity type enumeration for different login methods."""
    EMAIL = "email"
    PHONE = "phone"
    USERNAME = "username"
    OAUTH_GOOGLE = "oauth_google"
    OAUTH_GITHUB = "oauth_github"
    OAUTH_FACEBOOK = "oauth_facebook"
    OAUTH_APPLE = "oauth_apple"
    OAUTH_MICROSOFT = "oauth_microsoft"


# ========== Device Types ==========
class DeviceType(str, Enum):
    """Device type enumeration."""
    DESKTOP = "desktop"
    MOBILE = "mobile"
    TABLET = "tablet"
    UNKNOWN = "unknown"


# ========== Session States ==========
class SessionState(str, Enum):
    """Session state enumeration."""
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    TERMINATED = "terminated"


# ========== Token Types ==========
class TokenType(str, Enum):
    """Token type enumeration."""
    ACCESS = "access"
    REFRESH = "refresh"
    VERIFICATION = "verification"
    PASSWORD_RESET = "password_reset"


# ========== Attribute Data Types ==========
class AttributeDataType(str, Enum):
    """User attribute data type enumeration."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    JSON = "json"
    DATE = "date"
    DATETIME = "datetime"


# ========== Activity Actions ==========
class ActivityAction(str, Enum):
    """Activity action enumeration."""
    # Auth actions
    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    REGISTER = "auth.register"
    PASSWORD_CHANGE = "auth.password_change"
    PASSWORD_RESET_REQUEST = "auth.password_reset_request"
    PASSWORD_RESET_COMPLETE = "auth.password_reset_complete"

    # User actions
    PROFILE_UPDATE = "user.profile.update"
    PROFILE_VIEW = "user.profile.view"
    IDENTITY_ADD = "user.identity.add"
    IDENTITY_REMOVE = "user.identity.remove"
    IDENTITY_VERIFY = "user.identity.verify"
    AVATAR_UPLOAD = "user.avatar.upload"
    AVATAR_REMOVE = "user.avatar.remove"

    # Admin actions
    USER_SUSPEND = "admin.user.suspend"
    USER_ACTIVATE = "admin.user.activate"
    USER_SOFT_DELETE = "admin.user.soft_delete"
    USER_RECOVER = "admin.user.recover"
    USER_TERMINATE = "admin.user.terminate"
    ROLE_ASSIGN = "admin.role.assign"
    ROLE_REVOKE = "admin.role.revoke"
    PERMISSION_GRANT = "admin.permission.grant"
    PERMISSION_REVOKE = "admin.permission.revoke"

    # Security actions
    SESSION_TERMINATE = "security.session.terminate"
    DEVICE_REVOKE = "security.device.revoke"
    DEVICE_TRUST = "security.device.trust"

    # System actions
    SYSTEM_ERROR = "system.error"
    SYSTEM_WARNING = "system.warning"


# ========== Resource Types ==========
class ResourceType(str, Enum):
    """Resource type enumeration for activity tracking."""
    USER = "user"
    IDENTITY = "identity"
    PROFILE = "profile"
    ROLE = "role"
    PERMISSION = "permission"
    SESSION = "session"
    DEVICE = "device"
    AVATAR = "avatar"
    ATTRIBUTE = "attribute"
    ACTIVITY = "activity"


# ========== HTTP Status Messages ==========
class ResponseMessage(str, Enum):
    """Standard response messages."""
    SUCCESS = "Operation successful"
    CREATED = "Resource created successfully"
    UPDATED = "Resource updated successfully"
    DELETED = "Resource deleted successfully"
    NOT_FOUND = "Resource not found"
    UNAUTHORIZED = "Unauthorized access"
    FORBIDDEN = "Access forbidden"
    INVALID_CREDENTIALS = "Invalid credentials"
    EMAIL_EXISTS = "Email already exists"
    USERNAME_EXISTS = "Username already exists"
    WEAK_PASSWORD = "Password does not meet requirements"
    INVALID_TOKEN = "Invalid or expired token"
    VERIFICATION_FAILED = "Verification failed"
    RATE_LIMITED = "Too many requests"
    VALIDATION_ERROR = "Validation error"
    INTERNAL_ERROR = "Internal server error"


# ========== Error Codes ==========
class ErrorCode(str, Enum):
    """Standard error codes."""
    # Auth errors (1xxx)
    AUTH_INVALID_CREDENTIALS = "AUTH_1001"
    AUTH_INVALID_TOKEN = "AUTH_1002"
    AUTH_TOKEN_EXPIRED = "AUTH_1003"
    AUTH_UNAUTHORIZED = "AUTH_1004"

    # User errors (2xxx)
    USER_NOT_FOUND = "USER_2001"
    USER_EXISTS = "USER_2002"
    USER_SUSPENDED = "USER_2003"
    USER_DELETED = "USER_2004"

    # Validation errors (3xxx)
    VALIDATION_ERROR = "VAL_3001"
    VALIDATION_EMAIL = "VAL_3002"
    VALIDATION_PASSWORD = "VAL_3003"
    VALIDATION_PHONE = "VAL_3004"

    # Permission errors (4xxx)
    PERMISSION_DENIED = "PERM_4001"
    PERMISSION_INSUFFICIENT = "PERM_4002"

    # Resource errors (5xxx)
    RESOURCE_NOT_FOUND = "RES_5001"
    RESOURCE_CONFLICT = "RES_5002"
    RESOURCE_LOCKED = "RES_5003"

    # Rate limit errors (6xxx)
    RATE_LIMITED = "RATE_6001"

    # Server errors (7xxx)
    INTERNAL_ERROR = "SRV_7001"
    DATABASE_ERROR = "SRV_7002"
    CACHE_ERROR = "SRV_7003"


# ========== Response Headers ==========
class ResponseHeader(str, Enum):
    """Standard response header names."""
    REQUEST_ID = "X-Request-ID"
    RATE_LIMIT = "X-RateLimit-Limit"
    RATE_LIMIT_REMAINING = "X-RateLimit-Remaining"
    RATE_LIMIT_RESET = "X-RateLimit-Reset"
    TOTAL_PAGES = "X-Total-Pages"
    TOTAL_COUNT = "X-Total-Count"


# ========== Pagination ==========
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


# ========== Cache Keys ==========
class CacheKey(str, Enum):
    """Redis cache key patterns."""
    USER_PERMISSIONS = "user:{user_id}:permissions"
    USER_ROLES = "user:{user_id}:roles"
    USER_DATA = "user:{user_id}:data"
    SESSION = "session:{session_id}"
    RATE_LIMIT = "rate_limit:{user_id}:{endpoint}"
    AVATAR_URL = "avatar:{avatar_id}:url"


# Cache TTL (in seconds)
CACHE_TTL = {
    "user_permissions": 3600,  # 1 hour
    "user_roles": 3600,  # 1 hour
    "user_data": 1800,  # 30 minutes
    "session": 86400,  # 24 hours
    "rate_limit": 60,  # 1 minute
    "avatar_url": 604800,  # 7 days
}


# ========== Avatar Configuration ==========
AVATAR_FORMATS = ["jpg", "jpeg", "png", "webp"]
AVATAR_MAX_SIZE_MB = 5
AVATAR_MAX_DIMENSION = 4096
AVATAR_THUMBNAIL_SIZES = [64, 128, 256]


# ========== Password Requirements ==========
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
PASSWORD_REQUIRE_UPPERCASE = True
PASSWORD_REQUIRE_LOWERCASE = True
PASSWORD_REQUIRE_NUMBER = True
PASSWORD_REQUIRE_SPECIAL = True
PASSWORD_SPECIAL_CHARS = "!@#$%^&*()_+-=[]{}|;:,.<>?"


# ========== Token Configuration ==========
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7
VERIFICATION_CODE_EXPIRE_MINUTES = 15
PASSWORD_RESET_EXPIRE_HOURS = 1


# ========== Session Configuration ==========
SESSION_EXPIRE_HOURS = 24
MAX_SESSIONS_PER_USER = 10


# ========== Rate Limiting ==========
RATE_LIMIT_ENABLED = True
RATE_LIMIT_REQUESTS = 100
RATE_LIMIT_PERIOD_SECONDS = 60


# ========== File Upload ==========
MAX_UPLOAD_SIZE_BYTES = 5 * 1024 * 1024  # 5MB
CHUNK_SIZE = 8192  # 8KB chunks for file reading


# ========== Allowed Origins ==========
# Add your allowed CORS origins here
ALLOWED_ORIGINS: List[str] = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8000",
]


# ========== Logging ==========
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


# ========== Date Formats ==========
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M:%S"
ISO_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"


# ========== Regular Expressions ==========
import re

# Email validation regex (simple but effective)
EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)

# Phone validation regex (international)
PHONE_REGEX = re.compile(
    r"^\+?[1-9]\d{1,14}$"
)

# Username validation (alphanumeric, underscore, hyphen)
USERNAME_REGEX = re.compile(
    r"^[a-zA-Z0-9_-]{3,30}$"
)

# Strong password validation
PASSWORD_REGEX = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
)

# UUID validation
UUID_REGEX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE
)


# ========== API Version ==========
API_V1_PREFIX = "/api/v1"


# ========== Default System Roles ==========
SYSTEM_ROLES = {
    "super_admin": {
        "name": "Super Admin",
        "description": "Full system access",
        "level": 1000,
        "permissions": ["*"]
    },
    "admin": {
        "name": "Admin",
        "description": "Administrative access",
        "level": 800,
        "permissions": ["users.*", "roles.*", "permissions.*", "activities.view"]
    },
    "moderator": {
        "name": "Moderator",
        "description": "Content moderation access",
        "level": 500,
        "permissions": ["users.view", "users.suspend", "activities.view"]
    },
    "user": {
        "name": "User",
        "description": "Standard user access",
        "level": 100,
        "permissions": ["profile.*", "identity.*", "session.*"]
    }
}


# ========== Default System Permissions ==========
SYSTEM_PERMISSIONS = [
    # User permissions
    "users.view", "users.create", "users.update", "users.delete",
    "users.suspend", "users.activate", "users.soft_delete",
    "users.recover", "users.terminate",

    # Profile permissions
    "profile.view", "profile.update", "profile.delete",

    # Identity permissions
    "identity.view", "identity.create", "identity.update", "identity.delete",
    "identity.verify", "identity.set_primary",

    # Role permissions
    "roles.view", "roles.create", "roles.update", "roles.delete",
    "roles.assign", "roles.revoke",

    # Permission permissions
    "permissions.view", "permissions.create", "permissions.update", "permissions.delete",

    # Session permissions
    "sessions.view", "sessions.delete", "sessions.terminate_all",

    # Device permissions
    "devices.view", "devices.delete", "devices.trust",

    # Activity permissions
    "activities.view", "activities.export",

    # Media permissions
    "media.upload", "media.delete", "media.update",

    # Wildcard for all
    "*"
]


# ========== Timezone Defaults ==========
DEFAULT_TIMEZONE = "UTC"
DEFAULT_LOCALE = "en_US"
DEFAULT_LANGUAGE = "en"
DEFAULT_CURRENCY = "USD"
