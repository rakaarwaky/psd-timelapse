"""
Module: database.py

Tujuan:
    Menyediakan kontrak database yang stabil untuk API production (lazy-init, env override).

Masalah:
    Inisialisasi engine saat import bisa membuat startup gagal ketika DB/driver belum siap.

Solusi:
    Gunakan lazy initialization + DATABASE_URL override + status readiness terstruktur.
"""

from __future__ import annotations

import os
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

# Base import moved inside functions to avoid circularity
from src.infrastructure._01_platform._01_config.Config_Settings import settings

# Backward-compatible globals (initialized lazily)
engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None

_database_url_cache: str | None = None
_last_db_error: str | None = None


def _build_default_database_url() -> str:
    return (
        "postgresql://"
        f"{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@"
        f"{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    )


def get_database_url() -> str:
    """Resolve database URL with explicit env override priority."""
    global _database_url_cache

    if _database_url_cache:
        return _database_url_cache

    _database_url_cache = (
        os.environ.get("DATABASE_URL")
        or os.environ.get("SQLALCHEMY_DATABASE_URL")
        or _build_default_database_url()
    )
    return _database_url_cache


def _create_engine_from_url(database_url: str) -> Engine:
    kwargs: dict = {
        "pool_pre_ping": True,
        "echo": settings.LOG_LEVEL.lower() == "debug",
    }

    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_size"] = 10
        kwargs["max_overflow"] = 20

    return create_engine(database_url, **kwargs)


def get_engine() -> Engine:
    """Get SQLAlchemy engine lazily."""
    global engine, _last_db_error

    if engine is None:
        try:
            engine = _create_engine_from_url(get_database_url())
            _last_db_error = None
        except Exception as exc:  # pragma: no cover - fatal path, surfaced to caller
            _last_db_error = str(exc)
            raise

    return engine


def get_session_factory() -> sessionmaker[Session]:
    """Get session factory lazily."""
    global SessionLocal

    if SessionLocal is None:
        SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_engine(),
        )

    return SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency for database session."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def init_db() -> bool:
    """Initialize database tables. Returns False if DB is unavailable."""
    global _last_db_error

    try:
        from src.surfaces._00_api.models import Base

        Base.metadata.create_all(bind=get_engine())
        _last_db_error = None
        return True
    except Exception as exc:
        _last_db_error = str(exc)
        return False


def drop_db() -> bool:
    """Drop all tables. Returns False if operation fails."""
    global _last_db_error

    try:
        from src.surfaces._00_api.models import Base

        Base.metadata.drop_all(bind=get_engine())
        _last_db_error = None
        return True
    except Exception as exc:
        _last_db_error = str(exc)
        return False


def check_db_ready() -> tuple[bool, str]:
    """Lightweight readiness probe for DB connectivity."""
    global _last_db_error

    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        _last_db_error = None
        return True, "ok"
    except Exception as exc:
        _last_db_error = str(exc)
        return False, _last_db_error


def get_db_status() -> dict[str, object]:
    """Structured DB status for health/readiness responses."""
    ready, detail = check_db_ready()
    return {
        "ready": ready,
        "detail": detail,
        "database_url": get_database_url(),
    }


def get_last_db_error() -> str | None:
    return _last_db_error


__all__ = [
    "engine",
    "SessionLocal",
    "get_database_url",
    "get_engine",
    "get_session_factory",
    "get_db",
    "init_db",
    "drop_db",
    "check_db_ready",
    "get_db_status",
    "get_last_db_error",
]
