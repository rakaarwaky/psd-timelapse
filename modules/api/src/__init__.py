"""API module — AES-compliant exports."""

from .surface_api_surface import app, create_app
from .infrastructure_database import get_db, init_db
from .surface_security import get_current_user, require_admin, require_user
from .taxonomy_api_schemas import *
from .taxonomy_api_models import *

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
