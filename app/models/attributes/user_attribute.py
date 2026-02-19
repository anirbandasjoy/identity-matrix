"""
UserAttribute model - Extensible user attributes.
Allows storing arbitrary key-value data for users.
"""

from typing import Any, Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.config.constants import AttributeDataType


class UserAttribute(Base):
    """
    UserAttribute model - Extensible user attributes.

    Allows storing arbitrary key-value data for users.
    This enables the system to be extensible without schema changes.

    Attributes:
        id: Unique identifier
        user_id: Reference to User
        attribute_key: Attribute name/key
        attribute_value: Attribute value (JSONB for flexibility)
        data_type: Data type of the value
        is_public: Whether attribute is publicly visible
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    attribute_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )
    attribute_value: Mapped[Any] = mapped_column(
        JSONB,
        nullable=False
    )
    data_type: Mapped[AttributeDataType] = mapped_column(
        String(20),
        nullable=False,
        default=AttributeDataType.STRING
    )
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="attributes",
        lazy="selectin"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "attribute_key", name="uq_user_attribute"),
    )

    # Properties
    @property
    def value(self) -> Any:
        """Get the attribute value."""
        return self.attribute_value

    # Methods
    def update_value(self, value: Any, data_type: Optional[AttributeDataType] = None) -> None:
        """
        Update attribute value.

        Args:
            value: New value
            data_type: Optional data type (auto-detected if not provided)
        """
        if data_type is None:
            data_type = self._detect_data_type(value)
        self.attribute_value = value
        self.data_type = data_type

    def _detect_data_type(self, value: Any) -> AttributeDataType:
        """
        Detect data type from value.

        Args:
            value: Value to check

        Returns:
            Detected data type
        """
        if isinstance(value, bool):
            return AttributeDataType.BOOLEAN
        elif isinstance(value, int):
            return AttributeDataType.INTEGER
        elif isinstance(value, float):
            return AttributeDataType.FLOAT
        elif isinstance(value, str):
            return AttributeDataType.STRING
        elif isinstance(value, (dict, list)):
            return AttributeDataType.JSON
        else:
            return AttributeDataType.STRING

    def make_public(self) -> None:
        """Make attribute publicly visible."""
        self.is_public = True

    def make_private(self) -> None:
        """Make attribute private."""
        self.is_public = False

    @classmethod
    def create(
        cls,
        user_id: UUID,
        key: str,
        value: Any,
        data_type: Optional[AttributeDataType] = None,
        is_public: bool = False
    ):
        """
        Create a new user attribute.

        Args:
            user_id: User UUID
            key: Attribute key
            value: Attribute value
            data_type: Data type (auto-detected if not provided)
            is_public: Whether attribute is public

        Returns:
            UserAttribute instance
        """
        if data_type is None:
            # Will be auto-detected in update_value
            data_type = AttributeDataType.STRING

        return cls(
            user_id=user_id,
            attribute_key=key,
            attribute_value=value,
            data_type=data_type,
            is_public=is_public
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"UserAttribute(id={self.id}, user_id={self.user_id}, "
            f"key={self.attribute_key}, type={self.data_type.value})"
        )
