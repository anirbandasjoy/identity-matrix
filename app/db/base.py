"""
Database base configuration.
Includes engine setup, model base, and database utilities.
"""

from datetime import datetime
from typing import AsyncGenerator
from uuid import UUID, uuid4

from sqlalchemy import DateTime, event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.types import TypeDecorator, VARCHAR
from app.config.settings import settings
from app.config.logging_config import get_logger

logger = get_logger(__name__)


# ========== Custom UUID Type ==========
class UUIDType(TypeDecorator):
    """
    Custom UUID type for SQLAlchemy.
    Automatically converts between UUID and string.
    """

    impl = VARCHAR
    cache_ok = True

    def __init__(self, *args, **kwargs):
        kwargs["length"] = 36
        super().__init__(*args, **kwargs)

    def process_bind_param(self, value, dialect):
        """Convert Python UUID to string for storage."""
        if value is None:
            return None
        if not isinstance(value, UUID):
            return value
        return str(value)

    def process_result_value(self, value, dialect):
        """Convert stored string to Python UUID."""
        if value is None:
            return None
        if isinstance(value, UUID):
            return value
        try:
            return UUID(value)
        except (ValueError, AttributeError):
            return value


# ========== Base Model ==========
class Base(DeclarativeBase):
    """
    Base model class with common fields and functionality.
    All models should inherit from this class.
    """

    # Generate __tablename__ automatically from class name
    @declared_attr.directive
    def __tablename__(cls) -> str:
        """Generate table name from class name."""
        # Convert CamelCase to snake_case
        name = cls.__name__
        result = [name[0].lower()]
        for char in name[1:]:
            if char.isupper():
                result.extend(["_", char.lower()])
            else:
                result.append(char)
        return "".join(result) + "s"  # Add 's' for plural

    # Common columns for all models
    id: Mapped[UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid4,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.utcnow(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
        nullable=False
    )

    def __repr__(self) -> str:
        """String representation of the model."""
        class_name = self.__class__.__name__
        return f"{class_name}(id={self.id})"

    def to_dict(self) -> dict:
        """
        Convert model to dictionary.
        Override this method in child classes for custom serialization.
        """
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, UUID):
                value = str(value)
            elif isinstance(value, datetime):
                value = value.isoformat()
            result[column.name] = value
        return result


# ========== Soft Delete Mixin ==========
class SoftDeleteMixin:
    """
    Mixin for soft delete functionality.
    Adds deleted_at and deleted_by fields.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True
    )
    deleted_by: Mapped[UUID | None] = mapped_column(
        UUIDType,
        nullable=True
    )

    @property
    def is_deleted(self) -> bool:
        """Check if record is soft deleted."""
        return self.deleted_at is not None

    def soft_delete(self, deleted_by: UUID | None = None) -> None:
        """Mark record as deleted."""
        self.deleted_at = datetime.utcnow()
        self.deleted_by = deleted_by

    def restore(self) -> None:
        """Restore soft deleted record."""
        self.deleted_at = None
        self.deleted_by = None


# ========== Timestamp Mixin ==========
class TimestampMixin:
    """
    Mixin for timestamp fields.
    Alternative to Base's built-in timestamps.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.utcnow(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
        nullable=False
    )


# ========== Engine Setup ==========
def create_engine():
    """
    Create async database engine.
    """
    database_url = settings.get_db_url(async_driver=True)

    engine = create_async_engine(
        database_url,
        echo=settings.DB_ECHO,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
        # Performance optimizations
        pool_use_lifo=True,  # Use LIFO to reduce idle connections
        connect_args={
            "server_settings": {"jit": "off"},  # Disable JIT for better performance
            "connect_timeout": 10,
        }
    )

    # Add event listeners for logging (use sync_engine for async)
    @event.listens_for(engine.sync_engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        logger.debug("Database connection established")

    @event.listens_for(engine.sync_engine, "close")
    def receive_close(dbapi_conn, connection_record):
        logger.debug("Database connection closed")

    return engine


# Create engine instance
engine = create_engine()


# ========== Session Factory ==========
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


# ========== Database Session Dependency ==========
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async session generator for dependency injection.
    Usage in FastAPI:
        @app.get("/users")
        async def get_users(session: AsyncSession = Depends(get_session)):
            ...
    """
    async with async_session_factory() as session:
        try:
            yield session
        except Exception as e:
            logger.error(f"Database session error: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()


# ========== Database Utilities ==========
class DatabaseHelper:
    """
    Helper class for database operations.
    """

    @staticmethod
    async def init_database():
        """
        Initialize database tables.
        This should only be used for development/testing.
        Use Alembic migrations for production.
        """
        from app.db.base import Base
        async with engine.begin() as conn:
            logger.info("Creating database tables...")
            await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables created successfully")

    @staticmethod
    async def drop_database():
        """
        Drop all database tables.
        WARNING: This will delete all data!
        """
        from app.db.base import Base
        async with engine.begin() as conn:
            logger.warning("Dropping all database tables...")
            await conn.run_sync(Base.metadata.drop_all)
            logger.warning("All database tables dropped")

    @staticmethod
    async def check_connection() -> bool:
        """
        Check database connection.

        Returns:
            True if connection is successful
        """
        try:
            async with engine.connect() as conn:
                await conn.execute("SELECT 1")
            logger.info("Database connection check: OK")
            return True
        except Exception as e:
            logger.error(f"Database connection check failed: {e}")
            return False

    @staticmethod
    async def close_database():
        """Close database connections."""
        await engine.dispose()
        logger.info("Database connections closed")


# ========== Query Helpers ==========
class QueryBuilder:
    """
    Helper for building complex queries.
    """

    @staticmethod
    def with_deleted(query, model):
        """Include soft-deleted records in query."""
        return query

    @staticmethod
    def exclude_deleted(query, model):
        """Exclude soft-deleted records from query."""
        if hasattr(model, "deleted_at"):
            return query.where(model.deleted_at.is_(None))
        return query


# Export commonly used items
__all__ = [
    "Base",
    "UUIDType",
    "SoftDeleteMixin",
    "TimestampMixin",
    "engine",
    "async_session_factory",
    "get_session",
    "DatabaseHelper",
    "QueryBuilder",
]
