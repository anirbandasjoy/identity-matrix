"""
Custom validators for common validation scenarios.
"""

import re
import hashlib
from typing import List, Optional, Union
from email_validator import validate_email as EmailValidator, EmailNotValidError

from app.config.constants import (
    EMAIL_REGEX,
    PHONE_REGEX,
    USERNAME_REGEX,
    PASSWORD_REGEX,
    UUID_REGEX
)
from app.utils.exceptions import (
    EmailValidationException,
    PhoneValidationException,
    PasswordValidationException
)


class Validators:
    """
    Collection of validation methods.
    """

    @staticmethod
    def validate_email(email: str) -> str:
        """
        Validate email address format.

        Args:
            email: Email address to validate

        Returns:
            Normalized email address

        Raises:
            EmailValidationException: If email is invalid
        """
        if not email or not isinstance(email, str):
            raise EmailValidationException("Email is required")

        email = email.strip().lower()

        try:
            # Use email-validator for thorough validation
            validated = EmailValidator(email)
            return validated.email
        except EmailNotValidError:
            raise EmailValidationException(email)

    @staticmethod
    def validate_phone(phone: str) -> str:
        """
        Validate phone number format (international).

        Args:
            phone: Phone number to validate

        Returns:
            Normalized phone number

        Raises:
            PhoneValidationException: If phone is invalid
        """
        if not phone or not isinstance(phone, str):
            raise PhoneValidationException("Phone number is required")

        phone = phone.strip().replace(" ", "").replace("-", "")

        if not PHONE_REGEX.match(phone):
            raise PhoneValidationException(phone)

        return phone

    @staticmethod
    def validate_username(username: str) -> str:
        """
        Validate username format.

        Args:
            username: Username to validate

        Returns:
            Normalized username

        Raises:
            ValidationException: If username is invalid
        """
        if not username or not isinstance(username, str):
            raise ValueError("Username is required")

        username = username.strip()

        if not USERNAME_REGEX.match(username):
            raise ValueError(
                f"Username must be 3-30 characters, "
                f"alphanumeric, underscore, or hyphen only"
            )

        return username.lower()

    @staticmethod
    def validate_password(
        password: str,
        min_length: int = 8,
        require_uppercase: bool = True,
        require_lowercase: bool = True,
        require_number: bool = True,
        require_special: bool = True,
        special_chars: str = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    ) -> bool:
        """
        Validate password strength.

        Args:
            password: Password to validate
            min_length: Minimum password length
            require_uppercase: Require at least one uppercase letter
            require_lowercase: Require at least one lowercase letter
            require_number: Require at least one number
            require_special: Require at least one special character
            special_chars: String of allowed special characters

        Returns:
            True if password is valid

        Raises:
            PasswordValidationException: If password is invalid
        """
        if not password or not isinstance(password, str):
            raise PasswordValidationException("Password is required")

        errors = []

        if len(password) < min_length:
            errors.append(f"Password must be at least {min_length} characters long")

        if len(password) > 128:
            errors.append("Password must not exceed 128 characters")

        if require_uppercase and not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter")

        if require_lowercase and not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter")

        if require_number and not re.search(r"\d", password):
            errors.append("Password must contain at least one number")

        if require_special:
            if not any(char in special_chars for char in password):
                errors.append(f"Password must contain at least one special character ({special_chars})")

        if errors:
            raise PasswordValidationException("; ".join(errors))

        return True

    @staticmethod
    def validate_uuid(uuid_str: str) -> bool:
        """
        Validate UUID format.

        Args:
            uuid_str: UUID string to validate

        Returns:
            True if valid

        Raises:
            ValueError: If UUID is invalid
        """
        if not uuid_str or not isinstance(uuid_str, str):
            raise ValueError("UUID is required")

        if not UUID_REGEX.match(uuid_str):
            raise ValueError(f"Invalid UUID format: {uuid_str}")

        return True

    @staticmethod
    def validate_url(url: str) -> str:
        """
        Validate URL format.

        Args:
            url: URL to validate

        Returns:
            Normalized URL

        Raises:
            ValueError: If URL is invalid
        """
        if not url or not isinstance(url, str):
            raise ValueError("URL is required")

        url = url.strip()

        url_pattern = re.compile(
            r"^(https?:\/\/)?"  # optional http/https
            r"((([a-z\d]([a-z\d-]*[a-z\d])*)\.)+[a-z]{2,}|"  # domain
            r"((\d{1,3}\.){3}\d{1,3}))"  # OR ip
            r"(\:\d+)?(\/[-a-z\d%_.~+]*)*"  # optional port and path
            r"(\?[;&a-z\d%_.~+=-]*)?"  # optional query
            r"(\#[-a-z\d_]*)?$",  # optional fragment
            re.IGNORECASE
        )

        if not url_pattern.match(url):
            raise ValueError(f"Invalid URL format: {url}")

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        return url

    @staticmethod
    def validate_ip_address(ip: str) -> bool:
        """
        Validate IP address format (IPv4 and IPv6).

        Args:
            ip: IP address to validate

        Returns:
            True if valid

        Raises:
            ValueError: If IP is invalid
        """
        if not ip or not isinstance(ip, str):
            raise ValueError("IP address is required")

        # IPv4 pattern
        ipv4_pattern = re.compile(
            r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}"
            r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
        )

        # IPv6 pattern (simplified)
        ipv6_pattern = re.compile(
            r"^([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$|^::$|^::1$"
        )

        if not (ipv4_pattern.match(ip) or ipv6_pattern.match(ip)):
            raise ValueError(f"Invalid IP address format: {ip}")

        return True

    @staticmethod
    def validate_file_size(
        size: int,
        max_size: int
    ) -> bool:
        """
        Validate file size.

        Args:
            size: File size in bytes
            max_size: Maximum allowed size in bytes

        Returns:
            True if size is valid

        Raises:
            ValueError: If size exceeds maximum
        """
        if size > max_size:
            max_mb = max_size / (1024 * 1024)
            raise ValueError(
                f"File size {size} bytes exceeds maximum of {max_mb:.2f} MB"
            )

        return True

    @staticmethod
    def validate_image_format(
        filename: str,
        allowed_formats: List[str]
    ) -> str:
        """
        Validate image file format.

        Args:
            filename: Name of the file
            allowed_formats: List of allowed formats (without dot)

        Returns:
            File extension in lowercase

        Raises:
            ValueError: If format is not allowed
        """
        if not filename or not isinstance(filename, str):
            raise ValueError("Filename is required")

        # Get file extension
        parts = filename.rsplit(".", 1)
        if len(parts) != 2:
            raise ValueError("File must have an extension")

        extension = parts[1].lower()

        if extension not in [fmt.lower() for fmt in allowed_formats]:
            raise ValueError(
                f"File format '{extension}' is not allowed. "
                f"Allowed formats: {', '.join(allowed_formats)}"
            )

        return extension

    @staticmethod
    def sanitize_string(
        value: str,
        max_length: Optional[int] = None,
        allow_html: bool = False
    ) -> str:
        """
        Sanitize string input.

        Args:
            value: String to sanitize
            max_length: Maximum allowed length
            allow_html: Whether to allow HTML tags

        Returns:
            Sanitized string
        """
        if not value or not isinstance(value, str):
            return ""

        value = value.strip()

        if not allow_html:
            # Remove HTML tags
            value = re.sub(r"<[^>]+>", "", value)

        # Remove excessive whitespace
        value = re.sub(r"\s+", " ", value)

        if max_length and len(value) > max_length:
            value = value[:max_length]

        return value.strip()

    @staticmethod
    def validate_strong_password(
        password: str,
        min_length: int = 8,
        block_common: bool = True
    ) -> bool:
        """
        Validate strong password with additional checks.

        Args:
            password: Password to validate
            min_length: Minimum password length
            block_common: Whether to block common passwords

        Returns:
            True if password is strong

        Raises:
            PasswordValidationException: If password is weak
        """
        # First validate basic requirements
        Validators.validate_password(
            password=password,
            min_length=min_length,
            require_uppercase=True,
            require_lowercase=True,
            require_number=True,
            require_special=True
        )

        # Block common passwords
        if block_common:
            common_passwords = [
                "password", "password123", "qwerty", "abc123",
                "letmein", "monkey", "12345678", "football",
                "master", "hello", "lovely", "whatever"
            ]
            if password.lower() in common_passwords:
                raise PasswordValidationException(
                    "This password is too common. Please choose a stronger password."
                )

        # Check for sequential characters
        for i in range(len(password) - 3):
            if ord(password[i+1]) == ord(password[i]) + 1:
                if ord(password[i+2]) == ord(password[i]) + 2:
                    if ord(password[i+3]) == ord(password[i]) + 3:
                        raise PasswordValidationException(
                            "Password should not contain sequential characters"
                        )

        # Check for repeated characters
        if len(set(password)) < len(password) / 2:
            raise PasswordValidationException(
                "Password should not contain too many repeated characters"
            )

        return True


class HashHelper:
    """
    Helper for generating hashes for deduplication and verification.
    """

    @staticmethod
    def sha256_hash(content: Union[str, bytes]) -> str:
        """
        Generate SHA256 hash of content.

        Args:
            content: Content to hash (string or bytes)

        Returns:
            Hexadecimal hash string
        """
        if isinstance(content, str):
            content = content.encode("utf-8")

        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def md5_hash(content: Union[str, bytes]) -> str:
        """
        Generate MD5 hash of content.

        Args:
            content: Content to hash (string or bytes)

        Returns:
            Hexadecimal hash string
        """
        if isinstance(content, str):
            content = content.encode("utf-8")

        return hashlib.md5(content).hexdigest()

    @staticmethod
    def hash_file(file_path: str) -> str:
        """
        Generate SHA256 hash of a file.

        Args:
            file_path: Path to the file

        Returns:
            Hexadecimal hash string
        """
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as f:
            # Read file in chunks
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)

        return sha256_hash.hexdigest()
