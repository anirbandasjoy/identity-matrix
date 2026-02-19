"""
Auth2X - Main Application Entry Point

Production-Grade Authentication System
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.openapi.utils import get_openapi
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config.settings import settings
from app.config.logging_config import setup_logging
from app.config.constants import ResponseMessage, ErrorCode
from app.middleware.error_handler import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)

# Setup logging
logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug: {settings.DEBUG}")

    # Initialize Redis connection
    try:
        from app.db.redis import RedisManager
        await RedisManager.connect()
        logger.info("Redis connection established")
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}")

    # Check database connection
    try:
        from app.db.base import DatabaseHelper
        if await DatabaseHelper.check_connection():
            logger.info("Database connection check: OK")
        else:
            logger.warning("Database connection check: FAILED")
    except Exception as e:
        logger.warning(f"Database connection check failed: {e}")

    yield

    # Shutdown
    logger.info("Shutting down application...")

    # Close Redis connection
    try:
        from app.db.redis import RedisManager
        await RedisManager.close()
        logger.info("Redis connections closed")
    except Exception as e:
        logger.error(f"Error closing Redis: {e}")

    # Close database connections
    try:
        from app.db.base import DatabaseHelper
        await DatabaseHelper.close_database()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database: {e}")

    logger.info(f"{settings.APP_NAME} stopped")


# ========== Create FastAPI App ==========
app = FastAPI(
    title=settings.APP_NAME,
    description="Production-Grade Authentication System with 3-Layer Architecture",
    version=settings.APP_VERSION,
    docs_url=settings.DOCS_URL if settings.DOCS_ENABLED else None,
    redoc_url=settings.REDOC_URL if settings.DOCS_ENABLED else None,
    openapi_url=settings.OPENAPI_URL if settings.DOCS_ENABLED else None,
    lifespan=lifespan
)


# ========== CORS Middleware ==========
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)


# ========== Exception Handlers ==========
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)


# ========== Request Logging Middleware ==========
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Log all requests and responses."""
    import time
    from app.utils.helpers import IDGenerator

    # Generate request ID
    request_id = IDGenerator.generate_uuid_str()
    request.state.request_id = request_id

    # Start timer
    start_time = time.time()

    # Log request
    logger.info(
        f"Request: {request.method} {request.url.path} "
        f"(ID: {request_id})"
    )

    # Process request
    try:
        response = await call_next(request)

        # Calculate duration
        duration = time.time() - start_time

        # Log response
        logger.info(
            f"Response: {response.status_code} "
            f"(ID: {request_id}, Duration: {duration:.3f}s)"
        )

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response

    except Exception as e:
        # Log error
        duration = time.time() - start_time
        logger.error(
            f"Request failed: {str(e)} "
            f"(ID: {request_id}, Duration: {duration:.3f}s)"
        )
        raise


# ========== Static Files ==========
try:
    import os
    uploads_path = os.path.join(os.path.dirname(__file__), "..", "uploads")
    if os.path.exists(uploads_path):
        app.mount("/uploads", StaticFiles(directory=uploads_path), name="uploads")
        logger.info(f"Static files mounted at /uploads")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")


# ========== Root Endpoint ==========
@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with HTML documentation links."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Auth2X - Authentication System</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            .container {
                background: white;
                border-radius: 20px;
                padding: 60px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                max-width: 600px;
                text-align: center;
            }
            h1 {
                color: #667eea;
                margin-bottom: 10px;
                font-size: 48px;
            }
            .subtitle {
                color: #6b7280;
                font-size: 18px;
                margin-bottom: 40px;
            }
            .links {
                display: grid;
                gap: 15px;
            }
            a {
                display: block;
                padding: 15px 30px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                text-decoration: none;
                border-radius: 10px;
                font-weight: 600;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            a:hover {
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3);
            }
            .info {
                margin-top: 40px;
                padding-top: 30px;
                border-top: 1px solid #e5e7eb;
                color: #9ca3af;
                font-size: 14px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Auth2X</h1>
            <p class="subtitle">Production-Grade Authentication System</p>

            <div class="links">
                <a href="/docs">📚 API Documentation (Swagger)</a>
                <a href="/redoc">📖 API Documentation (ReDoc)</a>
                <a href="/api/v1/system/health">💚 Health Check</a>
                <a href="/api/v1/system/info">ℹ️ System Information</a>
                <a href="/openapi.json">🔧 OpenAPI Schema</a>
            </div>

            <div class="info">
                <p>Version: {version} | Environment: {environment}</p>
                <p style="margin-top: 10px;">3-Layer Architecture: User → Identity → Profile</p>
            </div>
        </div>
    </body>
    </html>
    """.format(
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT
    )


# ========== API Routes ==========
from app.api.v1.router import api_router

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# ========== Custom OpenAPI Schema ==========
def custom_openapi():
    """Generate custom OpenAPI schema with enhanced documentation."""
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="""
## Auth2X - Production-Grade Authentication System

### Architecture Overview

Auth2X implements a **3-layer user architecture** for maximum flexibility:

```
USER        → System existence
IDENTITY    → Login methods
PROFILE     → Human/business info
```

### Features

✅ **3-Layer Architecture** - User → Identity → Profile
✅ **Multiple Login Methods** - Email, Phone, Username, OAuth
✅ **RBAC** - Roles, Permissions, Access Control
✅ **Device Tracking** - Session and device management
✅ **Activity Logging** - Complete audit trail
✅ **Soft Delete** - User recovery capabilities
✅ **Global Avatar System** - Reusable media storage

### Authentication Flow

1. Register → User + Identity + Profile created
2. Login → Verify credentials → Create session → Issue tokens
3. Access → JWT validation → Permission check → Access granted/denied
4. Logout → Revoke tokens → Terminate session

### Error Handling

All errors follow a consistent format:

```json
{
  "success": false,
  "message": "Error description",
  "error_code": "ERROR_CODE",
  "errors": {}
}
```

### Pagination

List endpoints support pagination:

- `offset`: Number of items to skip (default: 0)
- `limit`: Number of items to return (default: 20, max: 100)

Response includes:

```json
{
  "pagination": {
    "total": 100,
    "offset": 0,
    "limit": 20,
    "current_page": 1,
    "total_pages": 5,
    "has_next": true,
    "has_prev": false
  }
}
```
        """,
        routes=app.routes,
    )

    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT access token from /api/v1/auth/login"
        }
    }

    # Add security to all routes (except auth endpoints)
    for path, path_item in openapi_schema["paths"].items():
        for method in path_item.values():
            if isinstance(method, dict) and "operationId" in method:
                # Skip auth endpoints
                if "/auth/" not in path or method in ["get", "delete"]:
                    method.setdefault("security", []).append({"bearerAuth": []})

    app.openapi_schema = openapi_schema
    return openapi_schema


app.openapi = custom_openapi


# ========== Run with Uvicorn ==========
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
