"""
System Router - Health, info, and diagnostic endpoints.
"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.config.settings import settings
from app.utils.response import ApiResponse


router = APIRouter()


# ========== Response Models ==========
class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    environment: str


class SystemInfoResponse(BaseModel):
    """System information response."""
    app_name: str
    version: str
    environment: str
    debug: bool
    features: dict


# ========== Endpoints ==========
@router.get("/health", tags=["System"])
async def health_check():
    """
    Health check endpoint.

    Returns the health status of the application and its dependencies.
    """
    health_status = {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }

    # Check Redis connection
    try:
        from app.db.redis import RedisManager
        if await RedisManager.ping():
            health_status["redis"] = "connected"
        else:
            health_status["redis"] = "disconnected"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["redis"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Check database connection
    try:
        from app.db.base import DatabaseHelper
        if await DatabaseHelper.check_connection():
            health_status["database"] = "connected"
        else:
            health_status["database"] = "disconnected"
            health_status["status"] = "unhealthy"
    except Exception as e:
        health_status["database"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"

    status_code = 200
    if health_status["status"] == "degraded":
        status_code = 200  # Still return 200 but with degraded status
    elif health_status["status"] == "unhealthy":
        status_code = 503

    return ApiResponse(
        data=health_status,
        status_code=status_code
    )


@router.get("/info", tags=["System"])
async def system_info():
    """
    System information endpoint.

    Returns detailed information about the application.
    """
    info = {
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
        "features": {
            "auth": {
                "access_token_expire_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
                "refresh_token_expire_days": settings.REFRESH_TOKEN_EXPIRE_DAYS,
                "password_min_length": settings.PASSWORD_MIN_LENGTH
            },
            "rate_limiting": {
                "enabled": settings.RATE_LIMIT_ENABLED,
                "requests": settings.RATE_LIMIT_REQUESTS,
                "period": settings.RATE_LIMIT_PERIOD
            },
            "upload": {
                "max_upload_size": settings.MAX_UPLOAD_SIZE,
                "allowed_formats": settings.ALLOWED_AVATAR_FORMATS
            },
            "pagination": {
                "default_page_size": settings.DEFAULT_PAGE_SIZE,
                "max_page_size": settings.MAX_PAGE_SIZE
            }
        },
        "docs": {
            "swagger": settings.DOCS_URL,
            "redoc": settings.REDOC_URL
        }
    }

    return ApiResponse.success(data=info)


@router.get("/ping", tags=["System"])
async def ping():
    """
    Simple ping endpoint for monitoring.
    """
    return {"pong": True}


__all__ = ["router"]
