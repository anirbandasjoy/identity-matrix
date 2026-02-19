"""
Application Settings with Pydantic-based environment validation.
All configuration is centralized here with proper validation.
"""

from functools import lru_cache
from typing import List, Optional, Union
from pydantic import field_validator, Field, field_serializer
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable validation."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # ========== Application ==========
    APP_NAME: str = "Auth2X"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = Field(default="development", pattern="^(development|staging|production)$")

    # ========== Server ==========
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    API_V1_PREFIX: str = "/api/v1"

    # ========== Database ==========
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://auth2x:auth2x_pass@localhost:5432/auth2x"
    )
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 0
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600
    DB_POOL_PRE_PING: bool = True

    # ========== Redis ==========
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    REDIS_MAX_CONNECTIONS: int = 50
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_SOCKET_CONNECT_TIMEOUT: int = 5
    REDIS_DECODE_RESPONSES: bool = True

    # ========== Security ==========
    SECRET_KEY: str = Field(
        default="change-this-secret-key-in-production",
        min_length=32
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Password Requirements
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_REQUIRE_UPPERCASE: bool = True
    PASSWORD_REQUIRE_LOWERCASE: bool = True
    PASSWORD_REQUIRE_NUMBER: bool = True
    PASSWORD_REQUIRE_SPECIAL: bool = True
    PASSWORD_SPECIAL_CHARS: str = "!@#$%^&*()_+-=[]{}|;:,.<>?"

    # ========== Email ==========
    SMTP_HOST: str = Field(default="smtp.gmail.com")
    SMTP_PORT: int = 587
    SMTP_USER: str = Field(default="")
    SMTP_PASSWORD: str = Field(default="")
    SMTP_FROM: str = Field(default="noreply@auth2x.com")
    SMTP_FROM_NAME: str = "Auth2X"
    SMTP_USE_TLS: bool = True

    # ========== OAuth ==========
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None

    # OAuth Redirect URIs
    OAUTH_REDIRECT_URI: Optional[str] = None

    # ========== Rate Limiting ==========
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds

    # ========== File Upload (Avatar) ==========
    MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024  # 5MB
    ALLOWED_AVATAR_FORMATS: List[str] = Field(default=["jpg", "jpeg", "png", "webp"])
    AVATAR_MAX_WIDTH: int = 4096
    AVATAR_MAX_HEIGHT: int = 4096
    AVATAR_THUMBNAIL_SIZES: List[int] = Field(default=[64, 128, 256])

    # Storage Configuration
    STORAGE_TYPE: str = Field(default="local", pattern="^(local|s3|cdn)$")
    STORAGE_PATH: str = Field(default="./uploads/avatars")
    STORAGE_BASE_URL: Optional[str] = None

    # S3 Configuration (if using S3)
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_S3_BUCKET: Optional[str] = None
    AWS_S3_REGION: str = "us-east-1"

    # ========== Cloudinary Configuration ==========
    CLOUDINARY_CLOUD_NAME: Optional[str] = None
    CLOUDINARY_API_KEY: Optional[str] = None
    CLOUDINARY_API_SECRET: Optional[str] = None
    CLOUDINARY_UPLOAD_PRESET: Optional[str] = None

    # ========== CORS ==========
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000", "http://localhost:8000"])
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = Field(default=["*"])
    CORS_ALLOW_HEADERS: List[str] = Field(default=["*"])

    # ========== Logging ==========
    LOG_LEVEL: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    LOG_FORMAT: str = Field(default="json", pattern="^(json|text)$")
    LOG_FILE: Optional[str] = None

    # ========== API Documentation ==========
    DOCS_ENABLED: bool = True
    DOCS_URL: str = "/docs"
    REDOC_URL: str = "/redoc"
    OPENAPI_URL: str = "/openapi.json"

    # ========== Session ==========
    SESSION_EXPIRE_HOURS: int = 24
    MAX_SESSIONS_PER_USER: int = 10

    # ========== Verification ==========
    VERIFICATION_CODE_LENGTH: int = 6
    VERIFICATION_CODE_EXPIRE_MINUTES: int = 15
    PASSWORD_RESET_TOKEN_EXPIRE_HOURS: int = 1

    # ========== Pagination ==========
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # ========== Background Tasks ==========
    CLEANUP_EXPIRED_SESSIONS_INTERVAL_HOURS: int = 1
    CLEANUP_REVOKED_TOKENS_INTERVAL_HOURS: int = 1

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            if not v or v.strip() == "":
                return ["http://localhost:3000", "http://localhost:8000"]
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("ALLOWED_AVATAR_FORMATS", mode="before")
    @classmethod
    def parse_avatar_formats(cls, v):
        """Parse allowed avatar formats from string or list."""
        if isinstance(v, str):
            if not v or v.strip() == "":
                return ["jpg", "jpeg", "png", "webp"]  # Default formats
            return [fmt.strip().lower() for fmt in v.split(",")]
        return v

    @field_validator("AVATAR_THUMBNAIL_SIZES", mode="before")
    @classmethod
    def parse_thumbnail_sizes(cls, v):
        """Parse thumbnail sizes from string or list."""
        if isinstance(v, str):
            return [int(size.strip()) for size in v.split(",")]
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate database URL format."""
        if not v.startswith(("postgresql://", "postgresql+asyncpg://")):
            raise ValueError(
                "DATABASE_URL must start with postgresql:// or postgresql+asyncpg://"
            )
        return v

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Validate secret key is not default in production."""
        if v == "change-this-secret-key-in-production":
            import warnings
            warnings.warn(
                "Using default SECRET_KEY. Please change this in production!",
                RuntimeWarning
            )
        return v

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT == "production"

    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.ENVIRONMENT == "development"

    def get_db_url(self, async_driver: bool = True) -> str:
        """Get database URL with specified driver."""
        url = self.DATABASE_URL
        if async_driver and not url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql://", "postgresql+asyncpg://")
        if not async_driver and url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql://")
        return url


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    This function ensures settings are loaded only once.
    """
    settings = Settings()
    # Validate critical settings
    if not settings.DATABASE_URL:
        raise ValueError("DATABASE_URL is required")
    if not settings.SECRET_KEY:
        raise ValueError("SECRET_KEY is required")
    return settings


# Export settings instance
settings = get_settings()
