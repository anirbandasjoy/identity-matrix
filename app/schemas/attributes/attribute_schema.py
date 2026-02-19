"""
User attribute schemas.
Request and response models for extensible user attributes.
"""

from datetime import datetime
from typing import Optional, Any, List
from uuid import UUID
from pydantic import BaseModel, Field

from app.config.constants import AttributeDataType
from app.schemas.base import UUIDModel, TimestampModel


# ========== Response Schemas ==========

class UserAttributeResponse(UUIDModel, TimestampModel):
    """User attribute response model."""
    user_id: UUID = Field(..., description="Associated user ID")
    attribute_key: str = Field(..., description="Attribute key/name")
    attribute_value: Any = Field(..., description="Attribute value (JSON)")
    data_type: AttributeDataType = Field(..., description="Data type")
    is_public: bool = Field(default=False, description="Whether attribute is public")
    is_searchable: bool = Field(default=False, description="Whether attribute is searchable")

    class Config:
        from_attributes = True


class UserAttributeListResponse(BaseModel):
    """List of user attributes."""
    attributes: List[UserAttributeResponse]
    total: int


class PublicAttributesResponse(BaseModel):
    """Public attributes for a user."""
    user_id: UUID = Field(..., description="User ID")
    attributes: dict = Field(default_factory=dict, description="Public key-value pairs")


# ========== Create/Update Schemas ==========

class UserAttributeCreate(BaseModel):
    """Create user attribute request."""
    attribute_key: str = Field(..., min_length=1, max_length=100, description="Attribute key")
    attribute_value: Any = Field(..., description="Attribute value")
    data_type: AttributeDataType = Field(default=AttributeDataType.STRING, description="Data type")
    is_public: bool = Field(default=False, description="Whether attribute is public")
    is_searchable: bool = Field(default=False, description="Whether attribute is searchable")


class UserAttributeUpdate(BaseModel):
    """Update user attribute request."""
    attribute_value: Any = Field(..., description="New attribute value")


class BulkAttributeUpdate(BaseModel):
    """Bulk update attributes request."""
    attributes: dict = Field(..., description="Key-value pairs to update")
    make_public: List[str] = Field(default_factory=list, description="Keys to make public")
    make_private: List[str] = Field(default_factory=list, description="Keys to make private")


# ========== Filter Schemas ==========

class AttributeFilter(BaseModel):
    """Attribute filter parameters."""
    attribute_key: Optional[str] = Field(default=None, description="Filter by key")
    data_type: Optional[AttributeDataType] = Field(default=None, description="Filter by data type")
    is_public: Optional[bool] = Field(default=None, description="Filter by visibility")
    is_searchable: Optional[bool] = Field(default=None, description="Filter by searchability")


__all__ = [
    "UserAttributeResponse",
    "UserAttributeListResponse",
    "PublicAttributesResponse",
    "UserAttributeCreate",
    "UserAttributeUpdate",
    "BulkAttributeUpdate",
    "AttributeFilter",
]
