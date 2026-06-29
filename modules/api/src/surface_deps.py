"""
Module: deps.py — FastAPI Dependency Injection for Database Sessions

Tujuan:
    Provide async database sessions to API endpoints via FastAPI's Depends().

Masalah:
    Endpoints need database access without managing session lifecycle manually.

Solusi:
    Reuse DatabaseManager singleton and expose get_db() as an async generator dependency.
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure._02_persistence._01_foundations.database_manager import (
    db_manager,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency: yields an async database session.

    Usage:
        @app.get("/endpoint")
        async def handler(db: AsyncSession = Depends(get_db)):
            ...
    """
    if not db_manager.session_factory:
        db_manager.initialize()

    async for session in db_manager.get_session():
        yield session
