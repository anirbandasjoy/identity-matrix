"""
Identity model - Login methods layer.
Allows multiple login methods per user (email, phone, username, OAuth).
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, Text, Boolean, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import ENUM as PGEnum, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.config.constants import IdentityType

# Create PostgreSQL ENUM for identity type
identity_type_enum = PGEnum(
    IdentityType,
    name="identity_type",
    create_type=True
)


class Identity(Base):
    """
    Identity model - Login methods.

    This model stores ALL login methods for a user.
    A user can have multiple identities:
    - Email + password
    - Phone + password
    - Username + password
    - OAuth (Google, GitHub, etc.)

    Attributes:
        id: Unique identifier
        user_id: Reference to User
        identity_type: Type of identity (email, phone, username, oauth_*)
        identifier: The login identifier (email, phone, username)
        verification_code: For email/phone verification
        verification_expires_at: Verification code expiry
        is_verified: Whether identity is verified
        password_hash: Hashed password (for email/phone/username)
        oauth_provider: OAuth provider name
        oauth_subject_id: Provider's user ID
        oauth_token_data: OAuth token information
        is_primary: Whether this is the primary identity
        last_login_at: Last successful login timestamp
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    # Foreign key to User
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Identity type
    identity_type: Mapped[IdentityType] = mapped_column(
        identity_type_enum,
        nullable=False,
        index=True
    )

    # The identifier (email, phone, username, etc.)
    identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )

    # Verification (for email/phone)
    verification_code: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True
    )
    verification_expires_at: Mapped[Optional[datetime]] = mapped_column(
        nullable=True
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    # Password (for email/phone/username identities)
    password_hash: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )

    # OAuth fields
    oauth_provider: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    oauth_subject_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    oauth_token_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Primary identity flag
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    # Last login
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        nullable=True
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="identities",
        lazy="selectin"
    )

    # Constraints
    __table_args__ = (
        # Ensure unique identity per user per type
        UniqueConstraint("user_id", "identity_type", "identifier", name="uq_user_identity"),
        # Ensure one primary identity per user
        Index("ix_identity_user_primary", "user_id", "is_primary"),
    )

    # Properties
    @property
    def requires_password(self) -> bool:
        """Check if this identity type requires a password."""
        return self.identity_type in [
            IdentityType.EMAIL,
            IdentityType.PHONE,
            IdentityType.USERNAME
        ]

    @property
    def is_oauth(self) -> bool:
        """Check if this is an OAuth identity."""
        return self.identity_type.value.startswith("oauth_")

    @property
    def provider(self) -> Optional[str]:
        """Get OAuth provider name."""
        if self.is_oauth:
            return self.identity_type.value.replace("oauth_", "")
        return None

    # Methods
    def set_password(self, password_hash: str) -> None:
        """Set password hash."""
        if not self.requires_password:
            raise ValueError(f"Identity type {self.identity_type} does not support password")
        self.password_hash = password_hash

    def set_verification_code(self, code: str, expires_at: datetime) -> None:
        """Set verification code and expiry."""
        self.verification_code = code
        self.verification_expires_at = expires_at

    def verify(self) -> None:
        """Mark identity as verified."""
        self.is_verified = True
        self.verification_code = None
        self.verification_expires_at = None

    def is_verification_valid(self, code: str) -> bool:
        """
        Check if verification code is valid.

        Args:
            code: Verification code to check

        Returns:
            True if code matches and not expired
        """
        if not self.verification_code:
            return False

        if self.verification_code != code:
            return False

        if self.verification_expires_at:
            from app.utils.helpers import DateTimeHelper
            if DateTimeHelper.is_expired(self.verification_expires_at):
                return False

        return True

    def record_login(self) -> None:
        """Record successful login."""
        from app.utils.helpers import DateTimeHelper
        self.last_login_at = DateTimeHelper.now_utc()

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"Identity(id={self.id}, type={self.identity_type.value}, "
            f"identifier={self.identifier}, is_primary={self.is_primary})"
        )
