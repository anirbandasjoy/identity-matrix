"""
Repositories package.
Provides data access layer for all models.
"""

# Base repository
from app.repositories.base import GenericRepository

# User repositories
from app.repositories.user.user_repository import UserRepository
from app.repositories.user.identity_repository import IdentityRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.user.device_repository import DeviceRepository
from app.repositories.user.session_repository import SessionRepository
from app.repositories.user.refresh_token_repository import RefreshTokenRepository

# RBAC repositories
from app.repositories.rbac.role_repository import RoleRepository
from app.repositories.rbac.permission_repository import PermissionRepository
from app.repositories.rbac.user_role_repository import UserRoleRepository

# Activity repositories
from app.repositories.activity.activity_repository import ActivityRepository

# Media repositories
from app.repositories.media.avatar_repository import AvatarRepository

# Attribute repositories
from app.repositories.attributes.attribute_repository import UserAttributeRepository

__all__ = [
    # Base
    "GenericRepository",
    # User
    "UserRepository",
    "IdentityRepository",
    "ProfileRepository",
    "DeviceRepository",
    "SessionRepository",
    "RefreshTokenRepository",
    # RBAC
    "RoleRepository",
    "PermissionRepository",
    "UserRoleRepository",
    # Activity
    "ActivityRepository",
    # Media
    "AvatarRepository",
    # Attributes
    "UserAttributeRepository",
]
