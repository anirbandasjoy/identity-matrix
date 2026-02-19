"""
Pagination utilities.
Provides helpers for pagination calculations and validation.
"""

from typing import Generic, List, Optional, Tuple, TypeVar

from pydantic import BaseModel, Field, field_validator

from app.config.constants import DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE


T = TypeVar("T")


class PaginationParams(BaseModel):
    """
    Pagination parameters for API requests.
    """

    offset: int = Field(default=0, ge=0, description="Number of items to skip")
    limit: int = Field(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Number of items to return per page"
    )

    @field_validator("limit")
    @classmethod
    def validate_limit(cls, v: int) -> int:
        """Ensure limit is within bounds."""
        return min(max(1, v), MAX_PAGE_SIZE)

    @classmethod
    def from_page(cls, page: int = DEFAULT_PAGE, page_size: int = DEFAULT_PAGE_SIZE) -> "PaginationParams":
        """
        Create pagination params from page number and page size.

        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page

        Returns:
            PaginationParams instance
        """
        offset = (page - 1) * page_size
        return cls(offset=offset, limit=page_size)

    def to_page(self) -> Tuple[int, int]:
        """
        Convert to page number and page size.

        Returns:
            Tuple of (page_number, page_size)
        """
        page = (self.offset // self.limit) + 1 if self.limit > 0 else 1
        return page, self.limit


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Generic paginated response model.
    """

    data: List[T] = Field(default_factory=list, description="List of items")
    total: int = Field(default=0, ge=0, description="Total number of items")
    offset: int = Field(default=0, ge=0, description="Current offset")
    limit: int = Field(default=DEFAULT_PAGE_SIZE, ge=1, description="Current page size")
    current_page: int = Field(default=1, ge=1, description="Current page number")
    total_pages: int = Field(default=1, ge=1, description="Total number of pages")
    has_next: bool = Field(default=False, description="Whether there is a next page")
    has_prev: bool = Field(default=False, description="Whether there is a previous page")

    @classmethod
    def create(
        cls,
        data: List[T],
        total: int,
        offset: int,
        limit: int
    ) -> "PaginatedResponse[T]":
        """
        Create a paginated response.

        Args:
            data: List of items
            total: Total number of items
            offset: Current offset
            limit: Current page size

        Returns:
            PaginatedResponse instance
        """
        total_pages = (total + limit - 1) // limit if limit > 0 else 1
        current_page = (offset // limit) + 1 if limit > 0 else 1

        return cls(
            data=data,
            total=total,
            offset=offset,
            limit=limit,
            current_page=current_page,
            total_pages=total_pages,
            has_next=current_page < total_pages,
            has_prev=current_page > 1
        )


class PaginationHelper:
    """
    Helper class for pagination calculations.
    """

    @staticmethod
    def calculate_offset(page: int, page_size: int) -> int:
        """
        Calculate offset from page number and page size.

        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page

        Returns:
            Offset value
        """
        return (page - 1) * page_size

    @staticmethod
    def calculate_total_pages(total: int, page_size: int) -> int:
        """
        Calculate total number of pages.

        Args:
            total: Total number of items
            page_size: Number of items per page

        Returns:
            Total number of pages
        """
        if page_size <= 0:
            return 1
        return (total + page_size - 1) // page_size

    @staticmethod
    def calculate_current_page(offset: int, page_size: int) -> int:
        """
        Calculate current page number from offset and page size.

        Args:
            offset: Current offset
            page_size: Number of items per page

        Returns:
            Current page number (1-indexed)
        """
        if page_size <= 0:
            return 1
        return (offset // page_size) + 1

    @staticmethod
    def has_next_page(offset: int, limit: int, total: int) -> bool:
        """
        Check if there is a next page.

        Args:
            offset: Current offset
            limit: Current page size
            total: Total number of items

        Returns:
            True if there is a next page
        """
        return offset + limit < total

    @staticmethod
    def has_prev_page(offset: int, limit: int) -> bool:
        """
        Check if there is a previous page.

        Args:
            offset: Current offset
            limit: Current page size

        Returns:
            True if there is a previous page
        """
        return offset > 0

    @staticmethod
    def paginate_list(
        items: List[T],
        offset: int,
        limit: int
    ) -> Tuple[List[T], int]:
        """
        Paginate a list.

        Args:
            items: List of items to paginate
            offset: Number of items to skip
            limit: Number of items to return

        Returns:
            Tuple of (paginated_items, total_count)
        """
        total = len(items)
        start = offset
        end = offset + limit
        paginated = items[start:end]
        return paginated, total

    @staticmethod
    def get_pagination_meta(
        total: int,
        offset: int,
        limit: int
    ) -> dict:
        """
        Get pagination metadata.

        Args:
            total: Total number of items
            offset: Current offset
            limit: Current page size

        Returns:
            Dictionary with pagination metadata
        """
        total_pages = PaginationHelper.calculate_total_pages(total, limit)
        current_page = PaginationHelper.calculate_current_page(offset, limit)
        has_next = PaginationHelper.has_next_page(offset, limit, total)
        has_prev = PaginationHelper.has_prev_page(offset, limit)

        return {
            "total": total,
            "offset": offset,
            "limit": limit,
            "current_page": current_page,
            "total_pages": total_pages,
            "has_next": has_next,
            "has_prev": has_prev
        }


def paginate(
    offset: Optional[int] = None,
    limit: Optional[int] = None,
    page: Optional[int] = None,
    page_size: Optional[int] = None
) -> PaginationParams:
    """
    Create pagination parameters from various input formats.

    Args:
        offset: Offset value (overrides page/page_size)
        limit: Limit value (overrides page/page_size)
        page: Page number (1-indexed)
        page_size: Number of items per page

    Returns:
        PaginationParams instance
    """
    if offset is not None and limit is not None:
        return PaginationParams(offset=offset, limit=limit)
    elif page is not None and page_size is not None:
        return PaginationParams.from_page(page=page, page_size=page_size)
    else:
        return PaginationParams()
