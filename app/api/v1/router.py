"""
API v1 Router - Aggregates all API v1 routes.
"""

from fastapi import APIRouter

# Import all route modules
from app.api.v1.system.router import router as system_router
from app.api.v1.auth.router import router as auth_router
from app.api.v1.users.router import router as users_router
from app.api.v1.media.router import router as media_router
from app.api.v1.admin.router import router as admin_router


# Create main API router
api_router = APIRouter()

# Include all sub-routers
api_router.include_router(system_router, prefix="/system", tags=["System"])
api_router.include_router(auth_router, tags=["Authentication"])
api_router.include_router(users_router, tags=["Users"])
api_router.include_router(media_router, tags=["Media"])
api_router.include_router(admin_router, tags=["Admin"])

# TODO: Add more routers as they are implemented
# api_router.include_router(security_router, prefix="/security", tags=["Security"])


__all__ = ["api_router"]
