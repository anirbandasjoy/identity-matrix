"""
Global Error Handlers.
Handles all exceptions and returns consistent error responses.
"""

from typing import Any
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config.logging_config import get_logger
from app.utils.response import ApiResponse
from app.utils.exceptions import Auth2XException

logger = get_logger(__name__)


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
) -> JSONResponse:
    """
    Handle HTTP exceptions.

    Args:
        request: Request instance
        exc: HTTP exception

    Returns:
        JSON response with error details
    """
    return ApiResponse.error(
        message=str(exc.detail),
        status_code=exc.status_code
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
) -> JSONResponse:
    """
    Handle validation errors.

    Args:
        request: Request instance
        exc: Validation exception

    Returns:
        JSON response with validation errors
    """
    errors = {}
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        errors[field] = error["msg"]

    logger.warning(f"Validation error: {errors}")

    return ApiResponse.validation_error(
        errors=errors
    )


async def generic_exception_handler(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """
    Handle all unhandled exceptions.

    Args:
        request: Request instance
        exc: Exception

    Returns:
        JSON response with error details
    """
    # Log the error
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(
        f"Unhandled exception (Request ID: {request_id}): {str(exc)}",
        exc_info=True
    )

    # Check if it's a custom exception
    if isinstance(exc, Auth2XException):
        return ApiResponse.error(
            message=exc.message,
            status_code=exc.status_code,
            error_code=exc.error_code,
            details=exc.details
        )

    # Return generic error response
    return ApiResponse.internal_error()


async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handle 404 errors.

    Args:
        request: Request instance
        exc: Exception

    Returns:
        JSON response
    """
    return ApiResponse.not_found(
        message=f"Route {request.url.path} not found"
    )


__all__ = [
    "http_exception_handler",
    "validation_exception_handler",
    "generic_exception_handler",
    "not_found_handler"
]
