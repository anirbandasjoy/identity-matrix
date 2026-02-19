"""
Database session management.
Provides session context managers and utilities.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import async_session_factory
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class SessionManager:
    """
    Manager for database sessions with automatic error handling.
    """

    @staticmethod
    @asynccontextmanager
    async def get_session(
        autocommit: bool = False,
        autoflush: bool = False
    ) -> AsyncGenerator[AsyncSession, None]:
        """
        Get a database session with automatic cleanup.

        Args:
            autocommit: Enable autocommit mode
            autoflush: Enable autoflush mode

        Yields:
            AsyncSession instance

        Example:
            async with SessionManager.get_session() as session:
                result = await session.execute(query)
        """
        async with async_session_factory() as session:
            try:
                yield session
                if autocommit:
                    await session.commit()
            except SQLAlchemyError as e:
                logger.error(f"Database error in session: {e}")
                await session.rollback()
                raise
            except Exception as e:
                logger.error(f"Unexpected error in session: {e}")
                await session.rollback()
                raise
            finally:
                # Session is automatically closed by context manager
                pass

    @staticmethod
    async def execute_in_transaction(
        callback,
        session: Optional[AsyncSession] = None
    ):
        """
        Execute a callback within a transaction.

        Args:
            callback: Async function to execute
            session: Optional existing session

        Returns:
            Result of callback

        Example:
            result = await SessionManager.execute_in_transaction(
                lambda session: session.execute(query)
            )
        """
        if session is not None:
            # Use existing session
            return await callback(session)

        # Create new session for transaction
        async with SessionManager.get_session() as session:
            return await callback(session)

    @staticmethod
    @asynccontextmanager
    async def begin_transaction(
        session: Optional[AsyncSession] = None
    ) -> AsyncGenerator[AsyncSession, None]:
        """
        Begin a database transaction.

        Args:
            session: Optional existing session

        Yields:
            AsyncSession in transaction

        Example:
            async with SessionManager.begin_transaction() as session:
                # perform operations
                pass  # auto-commit on success, rollback on error
        """
        if session is not None:
            async with session.begin():
                yield session
        else:
            async with async_session_factory() as session:
                async with session.begin():
                    yield session


class Transactional:
    """
    Decorator for running functions in a transaction.
    """

    def __init__(self, session_param: str = "session"):
        """
        Initialize decorator.

        Args:
            session_param: Name of the session parameter
        """
        self.session_param = session_param

    def __call__(self, func):
        """
        Decorator implementation.
        """
        async def wrapper(*args, **kwargs):
            # Check if session is already provided
            if self.session_param in kwargs:
                # Session provided, just call function
                return await func(*args, **kwargs)

            # No session provided, create one
            async with SessionManager.get_session() as session:
                kwargs[self.session_param] = session
                try:
                    result = await func(*args, **kwargs)
                    await session.commit()
                    return result
                except Exception as e:
                    await session.rollback()
                    logger.error(
                        f"Transaction error in {func.__name__}: {e}"
                    )
                    raise

        return wrapper


# ========== Batch Operations ==========
class BatchOperation:
    """
    Helper for batch database operations.
    """

    @staticmethod
    async def bulk_insert(
        session: AsyncSession,
        model,
        items: list,
        batch_size: int = 1000
    ) -> int:
        """
        Bulk insert items into database.

        Args:
            session: Database session
            model: Model class
            items: List of items to insert
            batch_size: Number of items per batch

        Returns:
            Number of inserted items
        """
        inserted = 0
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            session.add_all(batch)
            await session.flush()
            inserted += len(batch)
            logger.debug(f"Inserted batch of {len(batch)} items")

        return inserted

    @staticmethod
    async def bulk_update(
        session: AsyncSession,
        model,
        items: list,
        batch_size: int = 1000
    ) -> int:
        """
        Bulk update items in database.

        Args:
            session: Database session
            model: Model class
            items: List of items to update
            batch_size: Number of items per batch

        Returns:
            Number of updated items
        """
        updated = 0
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            for item in batch:
                await session.merge(item)
            await session.flush()
            updated += len(batch)
            logger.debug(f"Updated batch of {len(batch)} items")

        return updated

    @staticmethod
    async def bulk_delete(
        session: AsyncSession,
        items: list,
        batch_size: int = 1000
    ) -> int:
        """
        Bulk delete items from database.

        Args:
            session: Database session
            items: List of items to delete
            batch_size: Number of items per batch

        Returns:
            Number of deleted items
        """
        deleted = 0
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            for item in batch:
                await session.delete(item)
            await session.flush()
            deleted += len(batch)
            logger.debug(f"Deleted batch of {len(batch)} items")

        return deleted


# ========== Repository Mixin ==========
class RepositoryMixin:
    """
    Mixin for repository classes with common session management.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize repository.

        Args:
            session: Database session
        """
        self.session = session

    async def commit(self):
        """Commit current transaction."""
        await self.session.commit()

    async def rollback(self):
        """Rollback current transaction."""
        await self.session.rollback()

    async def flush(self):
        """Flush pending changes to database."""
        await self.session.flush()

    async def refresh(self, instance):
        """Refresh instance from database."""
        await self.session.refresh(instance)


# Export commonly used items
__all__ = [
    "SessionManager",
    "Transactional",
    "BatchOperation",
    "RepositoryMixin",
]
