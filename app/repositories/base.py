"""
Base repository with generic CRUD operations.
All repositories inherit from this to get standard database operations.
"""

from typing import Any, Generic, List, Optional, Type, TypeVar, Dict
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select, update, delete, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.config.logging_config import get_logger
from app.db.session import RepositoryMixin
from app.utils.pagination import PaginationParams, PaginatedResponse
from app.utils.exceptions import NotFoundException

# Generic type for model
ModelType = TypeVar("ModelType", bound=DeclarativeBase)
# Generic type for create schema
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
# Generic type for update schema
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class GenericRepository(RepositoryMixin, Generic[ModelType]):
    """
    Generic base repository with CRUD operations.

    Provides standard database operations for all models:
    - Create
    - Read (by ID, with filters, paginated)
    - Update
    - Delete (soft and hard)
    - Count
    - Exists

    Usage:
        class UserRepository(GenericRepository[User]):
            def __init__(self, session: AsyncSession):
                super().__init__(session, User)
    """

    def __init__(self, session: AsyncSession, model: Type[ModelType]):
        """
        Initialize repository.

        Args:
            session: Database session
            model: Model class
        """
        super().__init__(session)
        self.model = model
        self.logger = get_logger(f"{self.__class__.__name__}")

    # ========== CREATE ==========

    async def create(
        self,
        obj: ModelType
    ) -> ModelType:
        """
        Create a new record.

        Args:
            obj: Model instance to create

        Returns:
            Created model instance
        """
        self.session.add(obj)
        await self.flush()
        self.logger.debug(f"Created {self.model.__name__} with id={obj.id}")
        return obj

    async def bulk_create(
        self,
        objects: List[ModelType],
        batch_size: int = 1000
    ) -> List[ModelType]:
        """
        Bulk create records.

        Args:
            objects: List of model instances to create
            batch_size: Number of records per batch

        Returns:
            List of created model instances
        """
        from app.db.session import BatchOperation
        created = await BatchOperation.bulk_insert(
            self.session,
            self.model,
            objects,
            batch_size
        )
        self.logger.debug(f"Bulk created {created} {self.model.__name__} records")
        return objects

    # ========== READ ==========

    async def get_by_id(
        self,
        id: UUID
    ) -> Optional[ModelType]:
        """
        Get record by ID.

        Args:
            id: Record ID

        Returns:
            Model instance or None
        """
        stmt = select(self.model).where(self.model.id == id)
        result = await self.session.execute(stmt)
        obj = result.scalar_one_or_none()
        return obj

    async def get_by_id_or_fail(
        self,
        id: UUID
    ) -> ModelType:
        """
        Get record by ID or raise exception.

        Args:
            id: Record ID

        Returns:
            Model instance

        Raises:
            NotFoundException: If record not found
        """
        obj = await self.get_by_id(id)
        if obj is None:
            raise NotFoundException(
                f"{self.model.__name__} with id {id} not found"
            )
        return obj

    async def get_all(
        self,
        offset: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ModelType]:
        """
        Get all records with optional pagination and filters.

        Args:
            offset: Number of records to skip
            limit: Maximum number of records to return
            filters: Optional filters as dict

        Returns:
            List of model instances
        """
        stmt = select(self.model)

        # Apply filters
        if filters:
            for key, value in filters.items():
                if value is not None and hasattr(self.model, key):
                    stmt = stmt.where(getattr(self.model, key) == value)

        # Apply pagination
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_list(
        self,
        params: PaginationParams
    ) -> List[ModelType]:
        """
        Get paginated list.

        Args:
            params: Pagination parameters

        Returns:
            List of model instances
        """
        return await self.get_all(
            offset=params.offset,
            limit=params.limit
        )

    async def get_paginated(
        self,
        params: PaginationParams,
        filters: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        Get paginated response with total count.

        Args:
            params: Pagination parameters
            filters: Optional filters

        Returns:
            PaginatedResponse
        """
        # Get data
        data = await self.get_all(
            offset=params.offset,
            limit=params.limit,
            filters=filters
        )

        # Get total count
        total = await self.count(filters=filters)

        return PaginatedResponse.create(
            data=data,
            total=total,
            offset=params.offset,
            limit=params.limit
        )

    async def find(
        self,
        **filters
    ) -> List[ModelType]:
        """
        Find records matching filters.

        Args:
            **filters: Field=value pairs

        Returns:
            List of matching model instances
        """
        return await self.get_all(filters=filters)

    async def find_one(
        self,
        **filters
    ) -> Optional[ModelType]:
        """
        Find first record matching filters.

        Args:
            **filters: Field=value pairs

        Returns:
            Matching model instance or None
        """
        results = await self.get_all(limit=1, filters=filters)
        return results[0] if results else None

    async def find_one_or_fail(
        self,
        **filters
    ) -> ModelType:
        """
        Find first record matching filters or raise exception.

        Args:
            **filters: Field=value pairs

        Returns:
            Matching model instance

        Raises:
            NotFoundException: If no record found
        """
        obj = await self.find_one(**filters)
        if obj is None:
            raise NotFoundException(
                f"{self.model.__name__} matching filters not found"
            )
        return obj

    async def search(
        self,
        search_term: str,
        search_fields: List[str],
        offset: int = 0,
        limit: int = 100
    ) -> List[ModelType]:
        """
        Search records by term across specified fields.

        Args:
            search_term: Term to search for
            search_fields: List of field names to search
            offset: Pagination offset
            limit: Pagination limit

        Returns:
            List of matching model instances
        """
        conditions = []
        for field in search_fields:
            if hasattr(self.model, field):
                conditions.append(
                    getattr(self.model, field).ilike(f"%{search_term}%")
                )

        if not conditions:
            return []

        stmt = select(self.model).where(or_(*conditions))
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # ========== UPDATE ==========

    async def update(
        self,
        obj: ModelType
    ) -> ModelType:
        """
        Update an existing record.

        Args:
            obj: Model instance with updated values

        Returns:
            Updated model instance
        """
        await self.session.merge(obj)
        await self.flush()
        self.logger.debug(f"Updated {self.model.__name__} with id={obj.id}")
        return obj

    async def update_by_id(
        self,
        id: UUID,
        **updates
    ) -> Optional[ModelType]:
        """
        Update record by ID.

        Args:
            id: Record ID
            **updates: Field=value pairs to update

        Returns:
            Updated model instance or None
        """
        stmt = update(self.model).where(self.model.id == id).values(**updates)
        await self.session.execute(stmt)
        await self.flush()
        return await self.get_by_id(id)

    async def bulk_update(
        self,
        objects: List[ModelType],
        batch_size: int = 1000
    ) -> int:
        """
        Bulk update records.

        Args:
            objects: List of model instances to update
            batch_size: Number of records per batch

        Returns:
            Number of updated records
        """
        from app.db.session import BatchOperation
        updated = await BatchOperation.bulk_update(
            self.session,
            self.model,
            objects,
            batch_size
        )
        self.logger.debug(f"Bulk updated {updated} {self.model.__name__} records")
        return updated

    # ========== DELETE ==========

    async def delete(
        self,
        obj: ModelType
    ) -> bool:
        """
        Delete a record.

        Args:
            obj: Model instance to delete

        Returns:
            True if deleted
        """
        await self.session.delete(obj)
        await self.flush()
        self.logger.debug(f"Deleted {self.model.__name__} with id={obj.id}")
        return True

    async def delete_by_id(
        self,
        id: UUID
    ) -> bool:
        """
        Delete record by ID.

        Args:
            id: Record ID

        Returns:
            True if deleted, False if not found
        """
        obj = await self.get_by_id(id)
        if obj:
            return await self.delete(obj)
        return False

    async def bulk_delete(
        self,
        objects: List[ModelType],
        batch_size: int = 1000
    ) -> int:
        """
        Bulk delete records.

        Args:
            objects: List of model instances to delete
            batch_size: Number of records per batch

        Returns:
            Number of deleted records
        """
        from app.db.session import BatchOperation
        deleted = await BatchOperation.bulk_delete(
            self.session,
            objects,
            batch_size
        )
        self.logger.debug(f"Bulk deleted {deleted} {self.model.__name__} records")
        return deleted

    async def delete_all(
        self,
        filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Delete all records matching filters.

        Args:
            filters: Optional filters

        Returns:
            Number of deleted records
        """
        stmt = delete(self.model)

        if filters:
            for key, value in filters.items():
                if value is not None and hasattr(self.model, key):
                    stmt = stmt.where(getattr(self.model, key) == value)

        result = await self.session.execute(stmt)
        await self.flush()
        return result.rowcount

    # ========== COUNT ==========

    async def count(
        self,
        filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Count records.

        Args:
            filters: Optional filters

        Returns:
            Number of records
        """
        stmt = select(func.count(self.model.id))

        if filters:
            for key, value in filters.items():
                if value is not None and hasattr(self.model, key):
                    stmt = stmt.where(getattr(self.model, key) == value)

        result = await self.session.execute(stmt)
        return result.scalar() or 0

    # ========== EXISTS ==========

    async def exists(
        self,
        id: UUID
    ) -> bool:
        """
        Check if record exists by ID.

        Args:
            id: Record ID

        Returns:
            True if record exists
        """
        stmt = select(func.count(self.model.id)).where(self.model.id == id)
        result = await self.session.execute(stmt)
        count = result.scalar() or 0
        return count > 0

    async def exists_where(
        self,
        **filters
    ) -> bool:
        """
        Check if any record exists matching filters.

        Args:
            **filters: Field=value pairs

        Returns:
            True if any matching record exists
        """
        count = await self.count(filters=filters)
        return count > 0

    # ========== REFRESH ==========

    async def refresh(
        self,
        obj: ModelType
    ) -> ModelType:
        """
        Refresh instance from database.

        Args:
            obj: Model instance to refresh

        Returns:
            Refreshed model instance
        """
        await self.session.refresh(obj)
        return obj

    # ========== TRANSACTION HELPERS ==========

    async def commit(self):
        """Commit current transaction."""
        await self.session.commit()

    async def rollback(self):
        """Rollback current transaction."""
        await self.session.rollback()

    async def flush(self):
        """Flush pending changes."""
        await self.session.flush()
