"""
RBAC schemas.
Request and response models for Role-Based Access Control operations.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field

from app.schemas.base import UUIDModel, TimestampModel


# ========== Role Schemas ==========

class RoleResponse(UUIDModel, TimestampModel):
    """Role response model."""
    name: str = Field(..., description="Role display name")
    slug: str = Field(..., description="Role URL-safe identifier")
    description: Optional[str] = Field(default=None, description="Role description")
    level: int = Field(..., description="Role level (higher = more permissions)")
    is_system: bool = Field(default=False, description="Whether role is system-managed")

    class Config:
        from_attributes = True


class RoleDetailResponse(RoleResponse):
    """Role detail response with permissions."""
    permissions: List["PermissionResponse"] = Field(default_factory=list, description="Role permissions")
    user_count: int = Field(default=0, description="Number of users with this role")

    class Config:
        from_attributes = True


class RoleCreate(BaseModel):
    """Role creation request."""
    name: str = Field(..., min_length=1, max_length=100, description="Role name")
    slug: Optional[str] = Field(default=None, max_length=50, description="Role slug (auto-generated if not provided)")
    description: Optional[str] = Field(default=None, max_length=500, description="Role description")
    level: int = Field(default=0, ge=0, le=1000, description="Role level")
    permission_ids: List[UUID] = Field(default_factory=list, description="Permissions to assign")


class RoleUpdate(BaseModel):
    """Role update request."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    level: Optional[int] = Field(default=None, ge=0, le=1000)


class RoleListResponse(BaseModel):
    """Paginated list of roles."""
    roles: List[RoleResponse]
    total: int


class UserRoleResponse(BaseModel):
    """User role assignment response."""
    user_id: UUID = Field(..., description="User ID")
    role_id: UUID = Field(..., description="Role ID")
    role: RoleResponse = Field(..., description="Role details")
    granted_by: Optional[UUID] = Field(default=None, description="Admin who granted role")
    granted_at: datetime = Field(..., description="Role assignment timestamp")
    expires_at: Optional[datetime] = Field(default=None, description="Role expiration")

    @property
    def is_expired(self) -> bool:
        """Check if role assignment is expired."""
        if self.expires_at:
            return datetime.utcnow() > self.expires_at
        return False

    class Config:
        from_attributes = True


class AssignRoleRequest(BaseModel):
    """Assign role to user request."""
    role_id: UUID = Field(..., description="Role ID to assign")
    expires_at: Optional[datetime] = Field(default=None, description="Optional expiration")


# ========== Permission Schemas ==========

class PermissionResponse(UUIDModel, TimestampModel):
    """Permission response model."""
    resource: str = Field(..., description="Resource type (e.g., users, posts)")
    action: str = Field(..., description="Action (e.g., create, read, update, delete)")
    description: Optional[str] = Field(default=None, description="Permission description")

    @property
    def full_name(self) -> str:
        """Get full permission name (resource:action)."""
        return f"{self.resource}:{self.action}"

    class Config:
        from_attributes = True


class PermissionCreate(BaseModel):
    """Permission creation request."""
    resource: str = Field(..., min_length=1, max_length=50, description="Resource type")
    action: str = Field(..., min_length=1, max_length=50, description="Action")
    description: Optional[str] = Field(default=None, max_length=500, description="Permission description")


class PermissionUpdate(BaseModel):
    """Permission update request."""
    description: Optional[str] = Field(default=None, max_length=500)


class PermissionListResponse(BaseModel):
    """Paginated list of permissions."""
    permissions: List[PermissionResponse]
    total: int


class UserPermissionsResponse(BaseModel):
    """User permissions response."""
    user_id: UUID = Field(..., description="User ID")
    permissions: List[str] = Field(default_factory=list, description="Permission strings (resource:action)")
    roles: List[RoleResponse] = Field(default_factory=list, description="User roles")
    permissions_detail: List[PermissionResponse] = Field(default_factory=list, description="Full permission details")


# ========== Role-Permission Schemas ==========

class AssignPermissionRequest(BaseModel):
    """Assign permission to role request."""
    permission_id: UUID = Field(..., description="Permission ID to assign")


class BulkAssignPermissionsRequest(BaseModel):
    """Bulk assign permissions to role."""
    permission_ids: List[UUID] = Field(..., min_length=1, description="List of permission IDs")


class RemovePermissionRequest(BaseModel):
    """Remove permission from role request."""
    permission_id: UUID = Field(..., description="Permission ID to remove")


# ========== Access Control Schemas ==========

class CheckPermissionRequest(BaseModel):
    """Check permission request."""
    resource: str = Field(..., description="Resource to check")
    action: str = Field(..., description="Action to check")


class CheckPermissionResponse(BaseModel):
    """Check permission response."""
    has_permission: bool = Field(..., description="Whether user has permission")
    resource: str = Field(..., description="Resource checked")
    action: str = Field(..., description="Action checked")


class AccessControlListResponse(BaseModel):
    """ACL for a user."""
    user_id: UUID = Field(..., description="User ID")
    permissions: List[str] = Field(default_factory=list, description="All permission strings")
    roles: List[str] = Field(default_factory=list, description="Role slugs")


__all__ = [
    "RoleResponse",
    "RoleDetailResponse",
    "RoleCreate",
    "RoleUpdate",
    "RoleListResponse",
    "UserRoleResponse",
    "AssignRoleRequest",
    "PermissionResponse",
    "PermissionCreate",
    "PermissionUpdate",
    "PermissionListResponse",
    "UserPermissionsResponse",
    "AssignPermissionRequest",
    "BulkAssignPermissionsRequest",
    "RemovePermissionRequest",
    "CheckPermissionRequest",
    "CheckPermissionResponse",
    "AccessControlListResponse",
]
