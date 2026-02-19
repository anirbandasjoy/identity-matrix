"""
Profile model - Human/business information layer.
Contains user profile data that is not authentication-related.
"""

from datetime import datetime, date
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Profile(Base):
    """
    Profile model - Human/business information.

    This model stores profile information about the user.
    It's separate from the User model for clean separation of concerns.

    Attributes:
        id: Unique identifier
        user_id: Reference to User (one-to-one)
        display_name: Display name for the user
        first_name: First name
        last_name: Last name
        bio: User biography
        avatar_id: Reference to Avatar (global media table)
        locale: User locale (e.g., en_US)
        timezone: User timezone (e.g., UTC)
        language: User language code (e.g., en)
        currency: Preferred currency code
        phone_verified: Whether phone is verified
        email_verified: Whether email is verified
        birth_date: Date of birth
        gender: Gender identity
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    # Foreign key to User (one-to-one)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )

    # Basic info
    display_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    first_name: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    last_name: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )

    # Extended info
    bio: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Avatar reference (global media table)
    avatar_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("avatars.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Preferences
    locale: Mapped[str] = mapped_column(
        String(10),
        default="en_US",
        nullable=False
    )
    timezone: Mapped[str] = mapped_column(
        String(50),
        default="UTC",
        nullable=False
    )
    language: Mapped[str] = mapped_column(
        String(10),
        default="en",
        nullable=False
    )
    currency: Mapped[Optional[str]] = mapped_column(
        String(3),
        nullable=True
    )

    # Verification flags
    phone_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    email_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    # Personal info
    birth_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True
    )
    gender: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="profile",
        lazy="selectin"
    )

    avatar = relationship(
        "Avatar",
        lazy="selectin"
    )

    # Properties
    @property
    def full_name(self) -> str:
        """Get full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.display_name

    @property
    def initials(self) -> str:
        """Get initials from name."""
        if self.first_name and self.last_name:
            return f"{self.first_name[0]}{self.last_name[0]}".upper()
        return self.display_name[:2].upper()

    # Methods
    def update_name(
        self,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> None:
        """
        Update name fields.

        Args:
            first_name: New first name
            last_name: New last name
        """
        if first_name is not None:
            self.first_name = first_name
        if last_name is not None:
            self.last_name = last_name

        # Update display_name if both names provided
        if self.first_name and self.last_name:
            self.display_name = self.full_name

    def set_avatar(self, avatar_id: UUID) -> None:
        """
        Set avatar for profile.

        Args:
            avatar_id: Avatar UUID
        """
        self.avatar_id = avatar_id

    def remove_avatar(self) -> None:
        """Remove avatar from profile."""
        self.avatar_id = None

    def update_preferences(
        self,
        locale: Optional[str] = None,
        timezone: Optional[str] = None,
        language: Optional[str] = None,
        currency: Optional[str] = None
    ) -> None:
        """
        Update user preferences.

        Args:
            locale: User locale
            timezone: User timezone
            language: User language
            currency: Preferred currency
        """
        if locale is not None:
            self.locale = locale
        if timezone is not None:
            self.timezone = timezone
        if language is not None:
            self.language = language
        if currency is not None:
            self.currency = currency

    def mark_phone_verified(self, verified: bool = True) -> None:
        """Mark phone as verified/unverified."""
        self.phone_verified = verified

    def mark_email_verified(self, verified: bool = True) -> None:
        """Mark email as verified/unverified."""
        self.email_verified = verified

    def __repr__(self) -> str:
        """String representation."""
        return f"Profile(id={self.id}, user_id={self.user_id}, display_name={self.display_name})"
