"""
Module: api_surface.py

Tujuan:
    Menyediakan surface FastAPI production yang stabil untuk health/readiness dan routing API.

Masalah:
    Startup API bisa gagal total ketika dependency eksternal (DB/orchestrator) belum siap.

Solusi:
    Terapkan lifecycle tolerant-startup, pisahkan status health vs readiness, dan simpan status init di app.state.
"""

from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure src is in path
sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../"))
)

from .infrastructure_database import get_last_db_error, init_db
from .agent_lifecycle_manager import lifecycle_manager
from .surface_rate_limit import RateLimitMiddleware
from .routers import (
    auth_router,
    engine_router,
    jobs_router,
    media_router,
    projects_router,
    renders_router,
    system_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI application."""
    startup_error: str | None = None

    try:
        await lifecycle_manager.startup()
        app.state.orchestrator = lifecycle_manager.orchestrator
        app.state.engine = lifecycle_manager.engine
    except Exception as exc:  # pragma: no cover - exercised in real deployment failures
        startup_error = f"orchestrator_startup_failed: {exc}"
        app.state.orchestrator = None
        app.state.engine = None

    db_initialized = init_db()
    db_error = get_last_db_error()
    if not db_initialized:
        print(f"CRITICAL: Database initialization failed: {db_error}")

    app.state.startup_error = startup_error
    app.state.db_initialized = db_initialized
    app.state.db_error = db_error

    yield

    try:
        await lifecycle_manager.shutdown()
    except Exception:
        # Keep shutdown best-effort to avoid masking primary failures.
        pass


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="PsdTimelapse AES API",
        description="Backend API for managing PsdTimelapse render jobs",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8080",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(
        RateLimitMiddleware,
        requests_per_minute=60,
        requests_per_hour=1000,
    )

    app.include_router(system_router, prefix="/api")
    app.include_router(media_router, prefix="/api")
    app.include_router(engine_router, prefix="/api")
    app.include_router(auth_router)
    app.include_router(projects_router)
    app.include_router(renders_router)
    app.include_router(jobs_router)

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "status": "ok",
            "message": "PsdTimelapse AES API - See /docs for documentation",
        }

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api_surface:app", host="0.0.0.0", port=8000, reload=True)
