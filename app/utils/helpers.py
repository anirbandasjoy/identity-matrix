"""
Helper functions for common operations.
"""

import os
import uuid
import secrets
import string
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession


class IDGenerator:
    """
    Helper for generating various types of IDs and codes.
    """

    @staticmethod
    def generate_uuid() -> uuid.UUID:
        """Generate a random UUID4."""
        return uuid.uuid4()

    @staticmethod
    def generate_uuid_str() -> str:
        """Generate a random UUID4 as string."""
        return str(uuid.uuid4())

    @staticmethod
    def generate_verification_code(length: int = 6) -> str:
        """
        Generate a numeric verification code.

        Args:
            length: Length of the code

        Returns:
            Numeric verification code string
        """
        return "".join(secrets.choice(string.digits) for _ in range(length))

    @staticmethod
    def generate_alphanumeric_code(length: int = 8) -> str:
        """
        Generate an alphanumeric code.

        Args:
            length: Length of the code

        Returns:
            Alphanumeric code string
        """
        chars = string.ascii_uppercase + string.digits
        return "".join(secrets.choice(chars) for _ in range(length))

    @staticmethod
    def generate_token(
        length: int = 32,
        prefix: Optional[str] = None
    ) -> str:
        """
        Generate a secure random token.

        Args:
            length: Length of the token
            prefix: Optional prefix for the token

        Returns:
            Secure random token string
        """
        token = secrets.token_urlsafe(length)
        if prefix:
            token = f"{prefix}_{token}"
        return token

    @staticmethod
    def generate_api_key() -> str:
        """Generate an API key."""
        return secrets.token_urlsafe(32)

    @staticmethod
    def generate_reset_token() -> str:
        """Generate a password reset token."""
        return secrets.token_urlsafe(32)


class DateTimeHelper:
    """
    Helper for datetime operations.
    """

    @staticmethod
    def now_utc() -> datetime:
        """Get current UTC datetime."""
        return datetime.utcnow()

    @staticmethod
    def add_seconds(
        dt: datetime,
        seconds: int
    ) -> datetime:
        """Add seconds to datetime."""
        return dt + timedelta(seconds=seconds)

    @staticmethod
    def add_minutes(
        dt: datetime,
        minutes: int
    ) -> datetime:
        """Add minutes to datetime."""
        return dt + timedelta(minutes=minutes)

    @staticmethod
    def add_hours(
        dt: datetime,
        hours: int
    ) -> datetime:
        """Add hours to datetime."""
        return dt + timedelta(hours=hours)

    @staticmethod
    def add_days(
        dt: datetime,
        days: int
    ) -> datetime:
        """Add days to datetime."""
        return dt + timedelta(days=days)

    @staticmethod
    def is_expired(
        expiry_time: datetime,
        reference_time: Optional[datetime] = None
    ) -> bool:
        """
        Check if a datetime has expired.

        Args:
            expiry_time: Expiry datetime
            reference_time: Reference time (defaults to now)

        Returns:
            True if expired
        """
        if reference_time is None:
            reference_time = DateTimeHelper.now_utc()
        return expiry_time < reference_time

    @staticmethod
    def time_remaining(
        expiry_time: datetime,
        reference_time: Optional[datetime] = None
    ) -> timedelta:
        """
        Get time remaining until expiry.

        Args:
            expiry_time: Expiry datetime
            reference_time: Reference time (defaults to now)

        Returns:
            Timedelta until expiry
        """
        if reference_time is None:
            reference_time = DateTimeHelper.now_utc()
        return expiry_time - reference_time

    @staticmethod
    def format_datetime(
        dt: datetime,
        format_string: str = "%Y-%m-%d %H:%M:%S"
    ) -> str:
        """Format datetime to string."""
        return dt.strftime(format_string)

    @staticmethod
    def parse_datetime(
        dt_string: str,
        format_string: str = "%Y-%m-%d %H:%M:%S"
    ) -> datetime:
        """Parse datetime from string."""
        return datetime.strptime(dt_string, format_string)


class FileHelper:
    """
    Helper for file operations.
    """

    @staticmethod
    def ensure_directory(path: str) -> Path:
        """
        Ensure a directory exists, creating if necessary.

        Args:
            path: Directory path

        Returns:
            Path object
        """
        path_obj = Path(path)
        path_obj.mkdir(parents=True, exist_ok=True)
        return path_obj

    @staticmethod
    def get_file_extension(filename: str) -> str:
        """Get file extension without dot."""
        return Path(filename).suffix.lstrip(".").lower()

    @staticmethod
    def generate_filename(
        original_filename: str,
        prefix: Optional[str] = None
    ) -> str:
        """
        Generate a unique filename.

        Args:
            original_filename: Original filename
            prefix: Optional prefix

        Returns:
            Unique filename
        """
        extension = FileHelper.get_file_extension(original_filename)
        unique_id = IDGenerator.generate_uuid_str()

        if prefix:
            return f"{prefix}_{unique_id}.{extension}"
        return f"{unique_id}.{extension}"

    @staticmethod
    def get_file_size(file_path: str) -> int:
        """Get file size in bytes."""
        return os.path.getsize(file_path)

    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """
        Format file size in human-readable format.

        Args:
            size_bytes: Size in bytes

        Returns:
            Formatted size string
        """
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    @staticmethod
    def delete_file(file_path: str) -> bool:
        """
        Delete a file if it exists.

        Args:
            file_path: Path to the file

        Returns:
            True if deleted
        """
        path = Path(file_path)
        if path.exists():
            path.unlink()
            return True
        return False


class ImageHelper:
    """
    Helper for image operations.
    """

    @staticmethod
    def get_image_dimensions(file_path: str) -> Tuple[int, int]:
        """
        Get image dimensions.

        Args:
            file_path: Path to the image file

        Returns:
            Tuple of (width, height)

        Note:
            Requires PIL/Pillow to be installed
        """
        try:
            from PIL import Image
            with Image.open(file_path) as img:
                return img.size
        except ImportError:
            raise ImportError(
                "PIL/Pillow is required for image operations. "
                "Install it with: pip install Pillow"
            )

    @staticmethod
    def calculate_aspect_ratio(
        width: int,
        height: int
    ) -> float:
        """Calculate aspect ratio."""
        if height == 0:
            return 0
        return width / height

    @staticmethod
    def validate_image_dimensions(
        file_path: str,
        max_width: int,
        max_height: int
    ) -> bool:
        """
        Validate image dimensions are within limits.

        Args:
            file_path: Path to the image file
            max_width: Maximum allowed width
            max_height: Maximum allowed height

        Returns:
            True if dimensions are valid

        Raises:
            ValueError: If dimensions exceed maximum
        """
        width, height = ImageHelper.get_image_dimensions(file_path)

        if width > max_width or height > max_height:
            raise ValueError(
                f"Image dimensions {width}x{height} exceed "
                f"maximum allowed {max_width}x{max_height}"
            )

        return True


class StringHelper:
    """
    Helper for string operations.
    """

    @staticmethod
    def truncate(
        text: str,
        max_length: int,
        suffix: str = "..."
    ) -> str:
        """
        Truncate text to maximum length.

        Args:
            text: Text to truncate
            max_length: Maximum length
            suffix: Suffix to add if truncated

        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text
        return text[:max_length - len(suffix)] + suffix

    @staticmethod
    def slugify(text: str) -> str:
        """
        Convert text to slug format.

        Args:
            text: Text to slugify

        Returns:
            Slugified text
        """
        import re
        # Convert to lowercase
        text = text.lower()
        # Replace spaces with hyphens
        text = re.sub(r"\s+", "-", text)
        # Remove special characters
        text = re.sub(r"[^a-z0-9-]", "", text)
        # Remove consecutive hyphens
        text = re.sub(r"-+", "-", text)
        # Remove leading/trailing hyphens
        text = text.strip("-")
        return text

    @staticmethod
    def mask_email(email: str) -> str:
        """
        Mask email address for privacy.

        Args:
            email: Email address to mask

        Returns:
            Masked email (e.g., j***@example.com)
        """
        if "@" not in email:
            return email

        username, domain = email.split("@", 1)
        if len(username) <= 1:
            return f"{username}@{domain}"

        return f"{username[0]}***@{domain}"

    @staticmethod
    def mask_phone(phone: str) -> str:
        """
        Mask phone number for privacy.

        Args:
            phone: Phone number to mask

        Returns:
            Masked phone number
        """
        if len(phone) <= 4:
            return phone

        return phone[:2] + "****" + phone[-2:]


class QueryHelper:
    """
    Helper for database query operations.
    """

    @staticmethod
    async def count(
        session: AsyncSession,
        model
    ) -> int:
        """
        Count total records in a table.

        Args:
            session: Database session
            model: Model class

        Returns:
            Total count
        """
        result = await session.execute(select(func.count()).select_from(model))
        return result.scalar() or 0

    @staticmethod
    def apply_filters(
        query,
        filters: Dict[str, Any]
    ):
        """
        Apply filters to a query.

        Args:
            query: SQLAlchemy query
            filters: Dictionary of field: value pairs

        Returns:
            Filtered query
        """
        for field, value in filters.items():
            if value is not None:
                query = query.where(getattr(field, "__eq__")(value))
        return query

    @staticmethod
    def apply_pagination(
        query,
        offset: int = 0,
        limit: int = 100
    ):
        """
        Apply pagination to a query.

        Args:
            query: SQLAlchemy query
            offset: Offset value
            limit: Limit value

        Returns:
            Paginated query
        """
        return query.offset(offset).limit(limit)

    @staticmethod
    def apply_sorting(
        query,
        model,
        sort_by: str,
        sort_order: str = "asc"
    ):
        """
        Apply sorting to a query.

        Args:
            query: SQLAlchemy query
            model: Model class
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)

        Returns:
            Sorted query
        """
        field = getattr(model, sort_by, None)
        if field is None:
            return query

        if sort_order.lower() == "desc":
            return query.order_by(field.desc())
        return query.order_by(field.asc())


class ConversionHelper:
    """
    Helper for type conversions.
    """

    @staticmethod
    def to_bool(value: Any) -> bool:
        """Convert value to boolean."""
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "1", "yes", "on")
        if isinstance(value, (int, float)):
            return bool(value)
        return False

    @staticmethod
    def to_int(value: Any, default: int = 0) -> int:
        """Convert value to integer."""
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def to_str(value: Any, default: str = "") -> str:
        """Convert value to string."""
        if value is None:
            return default
        return str(value)
