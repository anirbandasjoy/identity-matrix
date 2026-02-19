"""
Standard API response utilities.
Provides consistent response formats across all endpoints.
"""

from typing import Any, Dict, Generic, List, Optional, TypeVar
from fastapi import status
from fastapi.responses import JSONResponse

from app.config.constants import ResponseMessage, ResponseHeader, ErrorCode


T = TypeVar("T")


class ApiResponse(Generic[T]):
    """
    Standard API response class.
    Provides consistent response format across all endpoints.
    """

    @staticmethod
    def success(
        data: Any = None,
        message: str = ResponseMessage.SUCCESS,
        status_code: int = status.HTTP_200_OK,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a success response.

        Args:
            data: Response data
            message: Success message
            status_code: HTTP status code
            headers: Additional headers

        Returns:
            JSONResponse with success format
        """
        content = {
            "success": True,
            "message": message,
            "data": data
        }

        return JSONResponse(
            content=content,
            status_code=status_code,
            headers=headers
        )

    @staticmethod
    def created(
        data: Any = None,
        message: str = ResponseMessage.CREATED,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a resource created response (201).

        Args:
            data: Created resource data
            message: Success message
            headers: Additional headers

        Returns:
            JSONResponse with 201 status
        """
        return ApiResponse.success(
            data=data,
            message=message,
            status_code=status.HTTP_201_CREATED,
            headers=headers
        )

    @staticmethod
    def no_content(
        message: str = ResponseMessage.DELETED,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a no content response (204).

        Args:
            message: Success message
            headers: Additional headers

        Returns:
            JSONResponse with 204 status
        """
        return JSONResponse(
            content={"success": True, "message": message},
            status_code=status.HTTP_204_NO_CONTENT,
            headers=headers
        )

    @staticmethod
    def error(
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: Optional[str] = None,
        errors: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create an error response.

        Args:
            message: Error message
            status_code: HTTP status code
            error_code: Application error code
            errors: Additional error details
            headers: Additional headers

        Returns:
            JSONResponse with error format
        """
        content = {
            "success": False,
            "message": message,
            "error_code": error_code,
            "errors": errors
        }

        return JSONResponse(
            content=content,
            status_code=status_code,
            headers=headers
        )

    @staticmethod
    def not_found(
        message: str = ResponseMessage.NOT_FOUND,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a not found response (404).

        Args:
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 404 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            headers=headers
        )

    @staticmethod
    def bad_request(
        message: str = ResponseMessage.VALIDATION_ERROR,
        errors: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a bad request response (400).

        Args:
            message: Error message
            errors: Validation errors
            headers: Additional headers

        Returns:
            JSONResponse with 400 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            errors=errors,
            headers=headers
        )

    @staticmethod
    def unauthorized(
        message: str = ResponseMessage.UNAUTHORIZED,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create an unauthorized response (401).

        Args:
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 401 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers=headers
        )

    @staticmethod
    def forbidden(
        message: str = "Access forbidden",
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a forbidden response (403).

        Args:
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 403 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            headers=headers
        )

    @staticmethod
    def conflict(
        message: str = "Resource conflict",
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a conflict response (409).

        Args:
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 409 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            headers=headers
        )

    @staticmethod
    def validation_error(
        errors: Dict[str, Any],
        message: str = ResponseMessage.VALIDATION_ERROR,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a validation error response (422).

        Args:
            errors: Validation errors
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 422 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            errors=errors,
            headers=headers
        )

    @staticmethod
    def rate_limited(
        retry_after: int,
        message: str = ResponseMessage.RATE_LIMITED,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a rate limited response (429).

        Args:
            retry_after: Seconds until retry
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 429 status
        """
        if headers is None:
            headers = {}
        headers["Retry-After"] = str(retry_after)

        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers=headers
        )

    @staticmethod
    def internal_error(
        message: str = ResponseMessage.INTERNAL_ERROR,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create an internal server error response (500).

        Args:
            message: Error message
            headers: Additional headers

        Returns:
            JSONResponse with 500 status
        """
        return ApiResponse.error(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            headers=headers
        )


class PaginatedResponse(JSONResponse, Generic[T]):
    """
    Paginated API response class.
    Provides consistent pagination format.
    """

    @staticmethod
    def create(
        data: List[Any],
        total: int,
        offset: int,
        limit: int,
        message: str = ResponseMessage.SUCCESS,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a paginated response.

        Args:
            data: List of items
            total: Total number of items
            offset: Current offset
            limit: Current page size
            message: Success message
            headers: Additional headers

        Returns:
            JSONResponse with pagination format
        """
        total_pages = (total + limit - 1) // limit if limit > 0 else 1
        current_page = (offset // limit) + 1 if limit > 0 else 1

        pagination = {
            "total": total,
            "count": len(data),
            "offset": offset,
            "limit": limit,
            "current_page": current_page,
            "total_pages": total_pages,
            "has_next": current_page < total_pages,
            "has_prev": current_page > 1
        }

        content = {
            "success": True,
            "message": message,
            "data": data,
            "pagination": pagination
        }

        # Add pagination headers
        if headers is None:
            headers = {}
        headers[ResponseHeader.TOTAL_COUNT] = str(total)
        headers[ResponseHeader.TOTAL_PAGES] = str(total_pages)

        return JSONResponse(
            content=content,
            status_code=status.HTTP_200_OK,
            headers=headers
        )


class MetaResponse(JSONResponse):
    """
    Response with additional metadata.
    Useful for responses that need extra information.
    """

    @staticmethod
    def create(
        data: Any,
        meta: Dict[str, Any],
        message: str = ResponseMessage.SUCCESS,
        status_code: int = status.HTTP_200_OK,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """
        Create a response with metadata.

        Args:
            data: Response data
            meta: Metadata dictionary
            message: Success message
            status_code: HTTP status code
            headers: Additional headers

        Returns:
            JSONResponse with metadata
        """
        content = {
            "success": True,
            "message": message,
            "data": data,
            "meta": meta
        }

        return JSONResponse(
            content=content,
            status_code=status_code,
            headers=headers
        )
