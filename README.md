# Auth2X - Production-Grade Authentication System

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11+-blue)](https://www.python.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)](https://www.postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-7-red)](https://redis.io)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A complete, enterprise-grade authentication system built with FastAPI, featuring a **3-layer user architecture** for maximum flexibility and reusability across any SaaS, ERP, HR, or custom application.

## 🏗️ Architecture

### 3-Layer User Design

Auth2X splits user data into three logical layers:

```
USER        → System existence (id, status, timestamps)
IDENTITY    → Login methods (email, phone, username, OAuth)
PROFILE     → Human/business info (name, avatar, preferences)
```

**Why this matters:**
- **Project-agnostic**: Reusable for ANY future application
- **Multiple identities per user**: Email + Phone + OAuth + Username
- **Clean separation**: Authentication data vs. profile data
- **Extensible**: Add new identity types without schema changes

### Complete System Features

✅ **3-Layer Architecture** (User → Identity → Profile)
✅ **Multiple Login Methods** (Email, Phone, Username, OAuth)
✅ **RBAC** (Roles, Permissions, Role-Permissions, User-Roles)
✅ **Device Tracking** (Device fingerprinting, session management)
✅ **Activity Logging** (Complete audit trail)
✅ **Soft Delete & Recovery** (User lifecycle management)
✅ **Global Avatar System** (Reusable media storage)
✅ **Full Admin Control** (User status management)
✅ **Rate Limiting** (Redis-based)
✅ **Comprehensive Security** (JWT tokens, refresh tokens, bcrypt)

## 📁 Project Structure

```
auth2x/
├── app/
│   ├── main.py                           # Application entry point
│   ├── config/                           # Configuration (settings, constants, logging)
│   ├── core/                             # Core utilities (security, deps, middleware)
│   ├── db/                               # Database (base, session, redis)
│   ├── models/                           # SQLModel database models
│   │   ├── user/                         # User, Identity, Profile, Device, Session
│   │   ├── rbac/                         # Role, Permission, UserRole
│   │   ├── media/                        # Avatar (global media)
│   │   ├── activity/                     # Activity logging
│   │   └── attributes/                   # Extensible user attributes
│   ├── schemas/                          # Pydantic schemas
│   ├── repositories/                     # Data access layer
│   ├── services/                         # Business logic layer
│   ├── api/                              # API endpoints
│   ├── utils/                            # Utilities (response, pagination, validators)
│   └── middleware/                       # Middleware (auth, rbac, rate limit)
├── tests/                                # Tests (unit, integration, e2e)
├── docker/                               # Docker configuration
│   ├── docker-compose.yml                # Full stack (app, postgres, redis, pgadmin)
│   ├── Dockerfile                        # Application container
│   ├── nginx/nginx.conf                  # Nginx configuration
│   └── postgres/init.sql                 # Database init script
├── .env.example                          # Environment template
├── requirements.txt                      # Dependencies
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 16+
- Redis 7+
- Docker (optional)

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd auth2x

# Copy environment file
cp .env.example .env

# Start all services
docker-compose -f docker/docker-compose.yml up -d

# Check logs
docker-compose -f docker/docker-compose.yml logs -f app

# Access the application
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# pgAdmin: http://localhost:5050
# Redis Commander: http://localhost:8081
```

### Option 2: Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your configuration

# Start PostgreSQL and Redis (or use Docker)
docker run -d -p 5432:5432 -e POSTGRES_USER=auth2x -e POSTGRES_PASSWORD=auth2x_pass -e POSTGRES_DB=auth2x postgres:16-alpine
docker run -d -p 6379:6379 redis:7-alpine

# Run migrations (when implemented)
# alembic upgrade head

# Run the application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📊 Database Schema

### Core Tables

**users** (System existence)
- `id`, `status`, `metadata`, `created_at`, `deleted_at`, `deleted_by`

**identities** (Login methods)
- `id`, `user_id`, `identity_type`, `identifier`, `is_verified`, `password_hash`, `oauth_provider`, `is_primary`

**profiles** (Human info)
- `id`, `user_id`, `display_name`, `avatar_id`, `locale`, `timezone`

**avatars** (Global media)
- `id`, `filename`, `storage_path`, `file_size`, `mime_type`, `width`, `height`, `hash`

### RBAC Tables

**roles**, **permissions**, **role_permissions**, **user_roles**

### Security Tables

**devices**, **sessions**, **refresh_tokens**, **activities**

## 🔐 API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login with credentials
- `POST /api/v1/auth/logout` - Logout and invalidate tokens
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/verify/email` - Verify email address
- `POST /api/v1/auth/password/reset` - Password reset flow

### User Management

- `GET /api/v1/users/me` - Get current user
- `PUT /api/v1/users/me` - Update profile
- `GET /api/v1/users/me/sessions` - List active sessions
- `DELETE /api/v1/users/me/sessions/{id}` - Terminate session

### Media

- `POST /api/v1/media/avatars` - Upload avatar
- `GET /api/v1/media/avatars/{id}` - Get avatar info
- `DELETE /api/v1/media/avatars/{id}` - Delete avatar

### Admin

- `GET /api/v1/admin/users` - List all users
- `POST /api/v1/admin/users/{id}/suspend` - Suspend user
- `POST /api/v1/admin/users/{id}/recover` - Recover deleted user
- `GET /api/v1/admin/roles` - Manage roles
- `GET /api/v1/admin/activities` - Activity logs

### System

- `GET /api/v1/system/health` - Health check
- `GET /api/v1/system/info` - System information

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test types
pytest -m unit           # Unit tests only
pytest -m integration    # Integration tests only
pytest -m auth           # Authentication tests only

# Run specific file
pytest tests/test_auth.py

# Run with verbose output
pytest -v
```

## 🛠️ Development

### Code Quality

```bash
# Format code
black app/
isort app/

# Lint code
flake8 app/
mypy app/

# Run pre-commit hooks
pre-commit run --all-files
```

### Adding New Features

1. **Model**: Add to `app/models/`
2. **Schema**: Add to `app/schemas/`
3. **Repository**: Add to `app/repositories/`
4. **Service**: Add to `app/services/`
5. **Router**: Add to `app/api/v1/`

## 🔒 Security Features

- **JWT Tokens**: Short-lived access tokens (30min) + refresh tokens (7 days)
- **Password Hashing**: bcrypt with 12 rounds
- **Rate Limiting**: Redis-based rate limiting per endpoint
- **Device Tracking**: Track all user devices and sessions
- **Activity Logging**: Complete audit trail of all actions
- **Soft Delete**: Users never hard-deleted (recoverable)
- **Session Management**: View and terminate active sessions
- **Admin Control**: Full user lifecycle management

## 📝 Configuration

Key environment variables (see `.env.example`):

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/auth2x

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-secret-key-min-32-characters
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Email
SMTP_HOST=smtp.gmail.com
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

## 📚 Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com)
- [SQLModel](https://sqlmodel.tiangolo.com)
- [PostgreSQL](https://www.postgresql.org)
- [Redis](https://redis.io)

---

**Note**: This is a complete authentication system designed for production use. It implements industry best practices for security, scalability, and maintainability.
