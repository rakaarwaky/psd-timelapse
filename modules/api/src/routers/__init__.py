"""
Package: routers

Tujuan:
    API routers untuk FastAPI application

Masalah:
    Butuh modular routing system untuk memisahkan endpoints berdasarkan domain

Solusi:
    Mengorganisasi routers dalam package berdasarkan domain (auth, projects, media, system)
"""

from .auth_router import router as auth_router
from .engine_router import router as engine_router
from .jobs_router import router as jobs_router
from .media_router import router as media_router
from .projects_router import router as projects_router
from .renders_router import router as renders_router
from .system_router import router as system_router

__all__ = [
    "auth_router",
    "projects_router",
    "renders_router",
    "engine_router",
    "media_router",
    "system_router",
    "jobs_router",
]
