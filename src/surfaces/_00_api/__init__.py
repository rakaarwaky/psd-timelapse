"""
Package: api_orchestrator

Tujuan:
    API Orchestrator untuk FastAPI backend - Production Layer

Masalah:
    Butuh struktur yang terorganisasi untuk API endpoints, models, schemas, dan security

Solusi:
    Modular architecture dengan routers, models, schemas, dan security terpisah
"""

from .api_surface import app, create_app
from .database import get_db, init_db
from .security import get_current_user, require_admin, require_user
from .schemas import *
from .models import *

__all__ = [
    # Application
    "app",
    "create_app",
    # Database
    "get_db",
    "init_db",
    # Security
    "get_current_user",
    "require_admin",
    "require_user",
    # Schemas
    "UserLogin",
    "UserRegister",
    "Token",
    "UserResponse",
    "ProjectCreate",
    "ProjectUpdate",
    "ProjectResponse",
    "RenderConfig",
    "RenderStart",
    "RenderResponse",
    "MediaUpload",
    "MediaResponse",
    "HealthResponse",
    "ErrorResponse",
    "MessageResponse",
    # Models
    "User",
    "Project",
    "RenderJob",
    "Media",
    "RefreshToken",
]
