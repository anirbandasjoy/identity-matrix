"""
Base Pydantic schemas.
Provides common models and mixins for all schemas.
"""

from datetime import datetime
from typing import Any, Generic, TypeVar, Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


# ========== Type Variables ==========
T = TypeVar('T')


# ========== Base Models ==========

class TimestampModel(BaseModel):
    """Base model with timestamp fields."""
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class UUIDModel(BaseModel):
    """Base model with UUID field."""
    id: UUID = Field(..., description="Unique identifier")


class MetadataModel(BaseModel):
    """Base model with JSONB metadata field."""
    metadata: dict = Field(default_factory=dict, description="Additional metadata")


# ========== Response Models ==========

class SuccessResponse(BaseModel, Generic[T]):
    """Standard success response wrapper."""
    success: bool = Field(default=True, description="Request status")
    message: str = Field(default="Success", description="Success message")
    data: Optional[T] = Field(default=None, description="Response data")


class ErrorResponse(BaseModel):
    """Standard error response wrapper."""
    success: bool = Field(default=False, description="Request status")
    message: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(default=None, description="Application-specific error code")
    details: Optional[dict] = Field(default=None, description="Additional error details")


class ValidationErrorResponse(ErrorResponse):
    """Validation error response with field details."""
    details: List[dict] = Field(default_factory=list, description="Field validation errors")


# ========== Pagination Models ==========

class PaginationInfo(BaseModel):
    """Pagination metadata."""
    total: int = Field(..., description="Total number of items", ge=0)
    count: int = Field(..., description="Number of items in current page", ge=0)
    offset: int = Field(..., description="Current offset", ge=0)
    limit: int = Field(..., description="Items per page", ge=1, le=100)
    current_page: int = Field(..., description="Current page number", ge=1)
    total_pages: int = Field(..., description="Total number of pages", ge=0)
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response wrapper."""
    success: bool = Field(default=True)
    message: str = Field(default="Success")
    data: List[T] = Field(default_factory=list, description="List of items")
    pagination: PaginationInfo = Field(..., description="Pagination metadata")

    @classmethod
    def create(
        cls,
        data: List[T],
        total: int,
        offset: int,
        limit: int
    ) -> "PaginatedResponse[T]":
        """Create paginated response from data and metadata."""
        current_page = (offset // limit) + 1 if limit > 0 else 1
        total_pages = (total + limit - 1) // limit if limit > 0 else 0

        return cls(
            data=data,
            pagination=PaginationInfo(
                total=total,
                count=len(data),
                offset=offset,
                limit=limit,
                current_page=current_page,
                total_pages=total_pages,
                has_next=current_page < total_pages,
                has_prev=current_page > 1
            )
        )


# ========== Common Request Models ==========

class PaginationParams(BaseModel):
    """Pagination parameters for list endpoints."""
    offset: int = Field(default=0, ge=0, description="Number of items to skip")
    limit: int = Field(default=20, ge=1, le=100, description="Number of items to return")

    @classmethod
    def from_page(cls, page: int = 1, page_size: int = 20) -> "PaginationParams":
        """Create pagination params from page number and size."""
        offset = (page - 1) * page_size
        return cls(offset=offset, limit=page_size)


class SortParams(BaseModel):
    """Sorting parameters."""
    sort_by: str = Field(default="created_at", description="Field to sort by")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$", description="Sort order")


class FilterParams(BaseModel):
    """Base filter parameters."""
    search: Optional[str] = Field(default=None, description="Search query")


# ========== Export All ==========
__all__ = [
    "TimestampModel",
    "UUIDModel",
    "MetadataModel",
    "SuccessResponse",
    "ErrorResponse",
    "ValidationErrorResponse",
    "PaginationInfo",
    "PaginatedResponse",
    "PaginationParams",
    "SortParams",
    "FilterParams",
]
