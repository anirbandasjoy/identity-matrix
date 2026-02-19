"""
API dependencies for FastAPI routes.
Provides reusable dependency injection functions.
"""

from typing import Optional
from uuid import UUID

from fastapi import Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.core.security import TokenManager
from app.db.base import get_session
from app.models.user import User
from app.repositories.user.user_repository import UserRepository
from app.utils.pagination import PaginationParams
from app.utils.exceptions import (
    UnauthorizedException,
    UserSuspendedException,
    UserDeletedException
)
from app.config.logging_config import get_logger

logger = get_logger(__name__)

# ========== Security Dependencies ==========
security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncSession:
    """
    Get database session dependency.

    Usage:
        @app.get("/users")
        async def get_users(session: AsyncSession = Depends(get_db)):
            ...
    """
    async with get_session() as session:
        yield session


async def get_current_user_optional(
    token: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Get current user from JWT token (optional).
    Returns None if no token provided or invalid.

    Usage:
        @app.get("/public")
        async def public_endpoint(user: Optional[User] = Depends(get_current_user_optional)):
            if user:
                return {"message": f"Hello {user.profile.display_name}"}
            return {"message": "Hello stranger"}
    """
    if not token:
        return None

    try:
        user_id = TokenManager.extract_user_id(token.credentials)
        user_repo = UserRepository(session)
        user = await user_repo.get_by_id(user_id)
        return user
    except Exception:
        return None


async def get_current_user(
    token: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user.

    Raises:
        UnauthorizedException: If token is invalid or user not found

    Usage:
        @app.get("/me")
        async def get_current_user_info(user: User = Depends(get_current_user)):
            return user
    """
    if not token:
        raise UnauthorizedException("Authentication required")

    try:
        user_id = TokenManager.extract_user_id(token.credentials)
        user_repo = UserRepository(session)
        user = await user_repo.get_by_id_or_fail(user_id)

        # Check if user can login
        if not user.can_login():
            if user.is_suspended:
                raise UserSuspendedException("User account is suspended")
            if user.is_deleted:
                raise UserDeletedException("User account is deleted")

        return user

    except Exception as e:
        if isinstance(e, (UnauthorizedException, UserSuspendedException, UserDeletedException)):
            raise
        raise UnauthorizedException("Invalid authentication token")


async def get_current_active_user(
    user: User = Depends(get_current_user)
) -> User:
    """
    Get current active user (alias for get_current_user).
    Ensures user is not suspended or deleted.
    """
    return user


async def require_permission(
    permission: str,
    user: User = Depends(get_current_user)
) -> User:
    """
    Require specific permission to access endpoint.

    Usage:
        @app.get("/admin/users")
        async def list_users(
            user: User = Depends(require_permission("users.view"))
        ):
            ...
    """
    # Check if user has permission
    # This will be implemented with PermissionService
    # For now, just return user (RBAC will be added in services)
    return user


async def require_role(
    role_name: str,
    user: User = Depends(get_current_user)
) -> User:
    """
    Require specific role to access endpoint.

    Usage:
        @app.delete("/admin/users/{id}")
        async def delete_user(
            user: User = Depends(require_role("admin"))
        ):
            ...
    """
    # Check if user has role
    # This will be implemented with RoleService
    # For now, just return user
    return user


def paginate(
    offset: int = 0,
    limit: int = 20
) -> PaginationParams:
    """
    Pagination dependency.

    Usage:
        @app.get("/users")
        async def get_users(
            params: PaginationParams = Depends(paginate)
        ):
            ...
    """
    return PaginationParams(offset=offset, limit=limit)


async def get_request_id(
    x_request_id: Optional[str] = Header(None, alias="X-Request-ID")
) -> str:
    """
    Get or generate request ID.

    Usage:
        @app.middleware("http")
        async def add_request_id(request: Request, call_next):
            request_id = x_request_id or generate_id()
            request.state.request_id = request_id
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
    """
    from app.utils.helpers import IDGenerator
    return x_request_id or IDGenerator.generate_uuid_str()


async def get_client_ip(
    x_forwarded_for: Optional[str] = Header(None, alias="X-Forwarded-For"),
    x_real_ip: Optional[str] = Header(None, alias="X-Real-IP")
) -> str:
    """
    Get client IP address from headers.

    Usage:
        @app.post("/login")
        async def login(
            request: Request,
            client_ip: str = Depends(get_client_ip)
        ):
            ...
    """
    if x_forwarded_for:
        # X-Forwarded-For can contain multiple IPs, first one is client
        return x_forwarded_for.split(",")[0].strip()
    elif x_real_ip:
        return x_real_ip
    else:
        # Return default if not found
        return "127.0.0.1"


async def get_user_agent(
    user_agent: Optional[str] = Header(None, alias="User-Agent")
) -> str:
    """
    Get user agent string.

    Usage:
        @app.post("/login")
        async def login(
            request: Request,
            user_agent: str = Depends(get_user_agent)
        ):
            ...
    """
    return user_agent or "Unknown"


__all__ = [
    "get_db",
    "get_current_user_optional",
    "get_current_user",
    "get_current_active_user",
    "require_permission",
    "require_role",
    "paginate",
    "get_request_id",
    "get_client_ip",
    "get_user_agent"
]
