"""
User Attribute repository.
Handles user attribute data access operations.
"""

from typing import List, Optional, Any
from uuid import UUID

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attributes.user_attribute import UserAttribute
from app.config.constants import AttributeDataType
from app.repositories.base import GenericRepository
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class UserAttributeRepository(GenericRepository[UserAttribute]):
    """Repository for UserAttribute model operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, UserAttribute)

    async def get_user_attributes(
        self,
        user_id: UUID,
        attribute_key: Optional[str] = None
    ) -> List[UserAttribute]:
        """
        Get attributes for a user.

        Args:
            user_id: User ID
            attribute_key: Optional specific key

        Returns:
            List of attributes
        """
        filters = {"user_id": user_id}
        if attribute_key:
            filters["attribute_key"] = attribute_key

        return await self.get_all(filters=filters)

    async def get_attribute(
        self,
        user_id: UUID,
        attribute_key: str
    ) -> Optional[UserAttribute]:
        """
        Get a specific attribute for a user.

        Args:
            user_id: User ID
            attribute_key: Attribute key

        Returns:
            UserAttribute or None
        """
        return await self.find_one(
            user_id=user_id,
            attribute_key=attribute_key
        )

    async def get_attribute_value(
        self,
        user_id: UUID,
        attribute_key: str,
        default: Any = None
    ) -> Any:
        """
        Get attribute value.

        Args:
            user_id: User ID
            attribute_key: Attribute key
            default: Default value if not found

        Returns:
            Attribute value or default
        """
        attribute = await self.get_attribute(user_id, attribute_key)
        return attribute.attribute_value if attribute else default

    async def set_attribute(
        self,
        user_id: UUID,
        attribute_key: str,
        attribute_value: Any,
        data_type: AttributeDataType = AttributeDataType.STRING,
        is_public: bool = False,
        is_searchable: bool = False
    ) -> UserAttribute:
        """
        Set an attribute for a user.

        Args:
            user_id: User ID
            attribute_key: Attribute key
            attribute_value: Attribute value
            data_type: Data type
            is_public: Whether public
            is_searchable: Whether searchable

        Returns:
            Created or updated attribute
        """
        # Check if exists
        existing = await self.get_attribute(user_id, attribute_key)

        if existing:
            # Update existing
            existing.attribute_value = attribute_value
            existing.data_type = data_type
            existing.is_public = is_public
            existing.is_searchable = is_searchable
            return await self.update(existing)

        # Create new
        attribute = UserAttribute(
            user_id=user_id,
            attribute_key=attribute_key,
            attribute_value=attribute_value,
            data_type=data_type,
            is_public=is_public,
            is_searchable=is_searchable
        )

        return await self.create(attribute)

    async def delete_attribute(
        self,
        user_id: UUID,
        attribute_key: str
    ) -> bool:
        """
        Delete an attribute.

        Args:
            user_id: User ID
            attribute_key: Attribute key

        Returns:
            True if deleted
        """
        attribute = await self.get_attribute(user_id, attribute_key)
        if attribute:
            await self.delete(attribute)
            return True
        return False

    async def get_public_attributes(
        self,
        user_id: UUID
    ) -> dict:
        """
        Get all public attributes for a user.

        Args:
            user_id: User ID

        Returns:
            Dict of public attributes
        """
        attributes = await self.find(user_id=user_id, is_public=True)

        return {
            attr.attribute_key: attr.attribute_value
            for attr in attributes
        }

    async def get_searchable_attributes(
        self,
        attribute_key: str,
        search_value: Any
    ) -> List[UserAttribute]:
        """
        Search by searchable attribute value.

        Args:
            attribute_key: Attribute key
            search_value: Value to search for

        Returns:
            List of matching attributes
        """
        return await self.find(
            attribute_key=attribute_key,
            attribute_value=search_value,
            is_searchable=True
        )

    async def bulk_set_attributes(
        self,
        user_id: UUID,
        attributes: dict,
        is_public: bool = False,
        is_searchable: bool = False
    ) -> List[UserAttribute]:
        """
        Bulk set attributes.

        Args:
            user_id: User ID
            attributes: Dict of key-value pairs
            is_public: Whether all are public
            is_searchable: Whether all are searchable

        Returns:
            List of created/updated attributes
        """
        results = []

        for key, value in attributes.items():
            # Auto-detect data type
            data_type = AttributeDataType.STRING
            if isinstance(value, bool):
                data_type = AttributeDataType.BOOLEAN
            elif isinstance(value, int):
                data_type = AttributeDataType.INTEGER
            elif isinstance(value, float):
                data_type = AttributeDataType.FLOAT
            elif isinstance(value, dict):
                data_type = AttributeDataType.JSON

            attribute = await self.set_attribute(
                user_id=user_id,
                attribute_key=key,
                attribute_value=value,
                data_type=data_type,
                is_public=is_public,
                is_searchable=is_searchable
            )
            results.append(attribute)

        return results

    async def delete_all_user_attributes(
        self,
        user_id: UUID
    ) -> int:
        """
        Delete all attributes for a user.

        Args:
            user_id: User ID

        Returns:
            Number of attributes deleted
        """
        attributes = await self.get_user_attributes(user_id)

        count = 0
        for attribute in attributes:
            await self.delete(attribute)
            count += 1

        return count

    async def get_all_attribute_keys(
        self,
        user_id: Optional[UUID] = None
    ) -> List[str]:
        """
        Get all unique attribute keys.

        Args:
            user_id: Optional user ID filter

        Returns:
            List of attribute keys
        """
        stmt = select(UserAttribute.attribute_key).distinct()

        if user_id:
            stmt = stmt.where(UserAttribute.user_id == user_id)

        result = await self.session.execute(stmt)
        return [r[0] for r in result.all()]

    async def search_by_attributes(
        self,
        filters: dict,
        offset: int = 0,
        limit: int = 50
    ) -> List[UserAttribute]:
        """
        Search users by attributes.

        Args:
            filters: Dict of attribute key-value pairs
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of matching attributes
        """
        # Build subqueries for each filter
        conditions = []
        for key, value in filters.items():
            conditions.append(
                and_(
                    UserAttribute.attribute_key == key,
                    UserAttribute.attribute_value == value
                )
            )

        if not conditions:
            return []

        stmt = select(UserAttribute).where(or_(*conditions))
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())


__all__ = ["UserAttributeRepository"]
