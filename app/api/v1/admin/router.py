"""
Admin API routes.
Provides endpoints for user, role, permission, and activity management.
"""

from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_db,
    get_current_user,
    get_current_active_user,
    require_permission,
    paginate,
    PaginationParams
)
from app.models.user.user import User
from app.models.rbac.role import Role
from app.schemas.user.user_schema import UserResponse, UserListResponse, UserStatusUpdate
from app.schemas.rbac.rbac_schema import (
    RoleResponse,
    RoleCreate,
    RoleUpdate,
    RoleListResponse,
    PermissionResponse,
    PermissionCreate,
    PermissionListResponse
)
from app.schemas.activity.activity_schema import ActivityListResponse
from app.services.user.user_service import UserService
from app.services.rbac.rbac_service import RoleService, PermissionService, AccessService
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.response import ApiResponse

router = APIRouter(prefix="/admin", tags=["Admin"])


# ========== User Management ==========
@router.get("/users", response_model=UserListResponse)
async def list_all_users(
    pagination: PaginationParams = Depends(paginate),
    status: Optional[str] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search by email or username"),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    List all users (admin only).

    Returns a paginated list of all users with optional filtering.
    Requires 'users:read' permission.
    """
    # Check permission
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)

    filters = {}
    if status:
        filters["status"] = status

    users, total = await user_service.list_users(
        offset=pagination.offset,
        limit=pagination.limit,
        filters=filters,
        search=search
    )

    return UserListResponse(
        data=users,
        pagination={
            "total": total,
            "offset": pagination.offset,
            "limit": pagination.limit
        }
    )


@router.get("/users/deleted", response_model=UserListResponse)
async def list_deleted_users(
    pagination: PaginationParams = Depends(paginate),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    List soft-deleted users (admin only).

    Returns a paginated list of users who have been soft deleted.
    Requires 'users:read' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)
    users, total = await user_service.list_users(
        offset=pagination.offset,
        limit=pagination.limit,
        filters={"status": "soft_deleted"}
    )

    return UserListResponse(
        data=users,
        pagination={
            "total": total,
            "offset": pagination.offset,
            "limit": pagination.limit
        }
    )


@router.put("/users/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: UUID,
    request: UserStatusUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Update user status (admin only).

    - **status**: New status (active, suspended, soft_deleted, terminated)

    Requires 'users:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)

    if request.status == "suspended":
        user = await user_service.suspend_user(user_id)
    elif request.status == "active":
        user = await user_service.activate_user(user_id)
    elif request.status == "soft_deleted":
        user = await user_service.soft_delete_user(
            user_id=user_id,
            deleted_by=current_user.id
        )
    elif request.status == "terminated":
        user = await user_service.terminate_user(user_id)
    else:
        return ApiResponse.error(
            message=f"Invalid status: {request.status}",
            status_code=400
        )

    return ApiResponse.success(
        data=user,
        message=f"User status updated to {request.status}"
    )


@router.post("/users/{user_id}/suspend", response_model=UserResponse)
async def suspend_user(
    user_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Suspend a user (admin only).

    Suspends the user account. User cannot login while suspended.
    Requires 'users:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)
    user = await user_service.suspend_user(user_id)

    return ApiResponse.success(
        data=user,
        message="User suspended successfully"
    )


@router.post("/users/{user_id}/activate", response_model=UserResponse)
async def activate_user(
    user_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Activate a user (admin only).

    Activates a suspended or recovered user account.
    Requires 'users:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)
    user = await user_service.activate_user(user_id)

    return ApiResponse.success(
        data=user,
        message="User activated successfully"
    )


@router.post("/users/{user_id}/soft-delete", response_model=UserResponse)
async def soft_delete_user(
    user_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Soft delete a user (admin only).

    Marks the user as deleted. Can be recovered within 30 days.
    Requires 'users:delete' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "delete"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)
    user = await user_service.soft_delete_user(
        user_id=user_id,
        deleted_by=current_user.id
    )

    return ApiResponse.success(
        data=user,
        message="User soft deleted successfully"
    )


@router.post("/users/{user_id}/recover", response_model=UserResponse)
async def recover_user(
    user_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Recover a soft-deleted user (admin only).

    Restores a soft-deleted user account.
    Requires 'users:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)
    user = await user_service.recover_user(user_id)

    return ApiResponse.success(
        data=user,
        message="User recovered successfully"
    )


@router.delete("/users/{user_id}/terminate")
async def terminate_user(
    user_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Permanently delete a user (admin only).

    **WARNING**: This action cannot be undone!
    Requires 'users:delete' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "delete"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    user_service = UserService(session)
    await user_service.terminate_user(user_id)

    return ApiResponse.success(
        message="User permanently deleted"
    )


@router.post("/users/{user_id}/roles/{role_id}")
async def assign_role_to_user(
    user_id: UUID,
    role_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Assign a role to a user (admin only).

    Grants the specified role to the user.
    Requires 'users:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    await role_service.assign_role_to_user(
        user_id=user_id,
        role_id=role_id,
        granted_by=current_user.id
    )

    return ApiResponse.success(
        message="Role assigned to user successfully"
    )


@router.delete("/users/{user_id}/roles/{role_id}")
async def revoke_role_from_user(
    user_id: UUID,
    role_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Revoke a role from a user (admin only).

    Removes the specified role from the user.
    Requires 'users:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "users", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    await role_service.revoke_role_from_user(user_id, role_id)

    return ApiResponse.success(
        message="Role revoked from user successfully"
    )


# ========== Role Management ==========
@router.get("/roles", response_model=RoleListResponse)
async def list_roles(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    List all roles.

    Returns a list of all roles in the system.
    Requires 'roles:read' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    roles = await role_service.list_roles()

    return RoleListResponse(
        data=roles,
        total=len(roles)
    )


@router.post("/roles", response_model=RoleResponse, status_code=201)
async def create_role(
    request: RoleCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Create a new role (admin only).

    - **name**: Role name
    - **slug**: URL-friendly slug
    - **description**: Role description
    - **level**: Permission level (lower = more permissions)
    - **permission_ids**: List of permission IDs to assign

    Requires 'roles:create' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "create"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    role = await role_service.create_role(
        name=request.name,
        slug=request.slug,
        description=request.description,
        level=request.level,
        permission_ids=request.permission_ids or []
    )

    return ApiResponse.success(
        data=role,
        message="Role created successfully"
    )


@router.get("/roles/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get role details.

    Returns role information including permissions.
    Requires 'roles:read' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    role = await role_service.get_role_with_permissions(role_id)

    if not role:
        return ApiResponse.error(
            message="Role not found",
            status_code=404
        )

    return ApiResponse.success(
        data=role,
        message="Role retrieved successfully"
    )


@router.put("/roles/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: UUID,
    request: RoleUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Update a role (admin only).

    - **name**: New role name
    - **description**: New description
    - **level**: New permission level

    Requires 'roles:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    role = await role_service.update_role(
        role_id=role_id,
        update_data=request.model_dump(exclude_unset=True)
    )

    return ApiResponse.success(
        data=role,
        message="Role updated successfully"
    )


@router.delete("/roles/{role_id}")
async def delete_role(
    role_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Delete a role (admin only).

    Cannot delete system roles.
    Requires 'roles:delete' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "delete"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    await role_service.delete_role(role_id)

    return ApiResponse.success(
        message="Role deleted successfully"
    )


@router.post("/roles/{role_id}/permissions/{permission_id}")
async def assign_permission_to_role(
    role_id: UUID,
    permission_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Assign a permission to a role (admin only).

    Grants the specified permission to the role.
    Requires 'roles:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    await role_service.assign_permission_to_role(role_id, permission_id)

    return ApiResponse.success(
        message="Permission assigned to role successfully"
    )


@router.delete("/roles/{role_id}/permissions/{permission_id}")
async def revoke_permission_from_role(
    role_id: UUID,
    permission_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Revoke a permission from a role (admin only).

    Removes the specified permission from the role.
    Requires 'roles:update' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "roles", "update"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    role_service = RoleService(session)
    await role_service.revoke_permission_from_role(role_id, permission_id)

    return ApiResponse.success(
        message="Permission revoked from role successfully"
    )


# ========== Permission Management ==========
@router.get("/permissions", response_model=PermissionListResponse)
async def list_permissions(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    List all permissions.

    Returns a list of all permissions in the system.
    Requires 'permissions:read' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "permissions", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    permission_service = PermissionService(session)
    permissions = await permission_service.list_permissions()

    return PermissionListResponse(
        data=permissions,
        total=len(permissions)
    )


@router.post("/permissions", response_model=PermissionResponse, status_code=201)
async def create_permission(
    request: PermissionCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Create a new permission (admin only).

    - **resource**: Resource name (e.g., users, roles)
    - **action**: Action name (e.g., read, create, update, delete)
    - **description**: Permission description

    Requires 'permissions:create' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "permissions", "create"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    permission_service = PermissionService(session)
    permission = await permission_service.create_permission(
        resource=request.resource,
        action=request.action,
        description=request.description
    )

    return ApiResponse.success(
        data=permission,
        message="Permission created successfully"
    )


# ========== Activity Logs ==========
@router.get("/activities", response_model=ActivityListResponse)
async def get_activity_logs(
    pagination: PaginationParams = Depends(paginate),
    user_id: Optional[UUID] = Query(None, description="Filter by user ID"),
    action: Optional[str] = Query(None, description="Filter by action"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get activity logs (admin only).

    Returns a paginated list of all activities with optional filtering.
    Requires 'activities:read' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "activities", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    activity_repo = ActivityRepository(session)

    filters = {}
    if user_id:
        filters["user_id"] = user_id
    if action:
        filters["action"] = action
    if resource_type:
        filters["resource_type"] = resource_type

    activities, total = await activity_repo.get_all(
        offset=pagination.offset,
        limit=pagination.limit,
        filters=filters
    )

    return ActivityListResponse(
        data=activities,
        pagination={
            "total": total,
            "offset": pagination.offset,
            "limit": pagination.limit
        }
    )


@router.get("/users/{user_id}/activities", response_model=ActivityListResponse)
async def get_user_activity_logs(
    user_id: UUID,
    pagination: PaginationParams = Depends(paginate),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get activity logs for a specific user (admin only).

    Returns a paginated list of activities for the specified user.
    Requires 'activities:read' permission.
    """
    access_service = AccessService(session)
    if not await access_service.can_access(current_user.id, "activities", "read"):
        return ApiResponse.error(
            message="Insufficient permissions",
            status_code=403
        )

    activity_repo = ActivityRepository(session)
    activities, total = await activity_repo.get_user_activities(
        user_id=user_id,
        offset=pagination.offset,
        limit=pagination.limit
    )

    return ActivityListResponse(
        data=activities,
        pagination={
            "total": total,
            "offset": pagination.offset,
            "limit": pagination.limit
        }
    )


__all__ = ["router"]
