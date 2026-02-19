"""
Enumeration utilities and base enums.
"""

from enum import Enum


class StrEnum(str, Enum):
    """
    String enumeration with lowercase values.
    All values are automatically converted to lowercase.
    """

    def _generate_next_value_(name, start, count, last_values):
        return name.lower()

    @classmethod
    def values(cls) -> list:
        """Get all enum values as a list."""
        return [member.value for member in cls]

    @classmethod
    def names(cls) -> list:
        """Get all enum names as a list."""
        return [member.name for member in cls]

    @classmethod
    def choices(cls) -> list:
        """Get all enum members as (value, name) tuples for use in choices."""
        return [(member.value, member.name) for member in cls]


class IntEnum(int, Enum):
    """
    Integer enumeration.
    """

    @classmethod
    def values(cls) -> list:
        """Get all enum values as a list."""
        return [member.value for member in cls]

    @classmethod
    def names(cls) -> list:
        """Get all enum names as a list."""
        return [member.name for member in cls]


# Re-export from constants for convenience
from app.config.constants import (
    UserStatus,
    IdentityType,
    DeviceType,
    SessionState,
    TokenType,
    AttributeDataType,
    ActivityAction,
    ResourceType,
    ResponseMessage,
    ErrorCode,
)

__all__ = [
    "StrEnum",
    "IntEnum",
    "UserStatus",
    "IdentityType",
    "DeviceType",
    "SessionState",
    "TokenType",
    "AttributeDataType",
    "ActivityAction",
    "ResourceType",
    "ResponseMessage",
    "ErrorCode",
]
