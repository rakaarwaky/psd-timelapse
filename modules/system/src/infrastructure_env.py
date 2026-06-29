"""
Module: env.py

Tujuan:
    Konfigurasi lingkungan eksekusi Alembic.

Masalah:
    Alembic perlu tahu cara terhubung ke database dan di mana mencari metadata model ORM untuk autogenerate.

Solusi:
    Setup script env.py yang mengintegrasikan db_settings dan model Base agar migrasi dapat berjalan secara online maupun offline.
"""

import asyncio
import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    ),
)

from src.infrastructure._01_platform._01_config import config as app_config
from src.infrastructure._02_persistence.persistence_protocol import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url():
    """Get database URL for migrations."""
    db_url = app_config.get("DB_URL", "")
    if not db_url:
        if app_config.get("DB_USER") and app_config.get("DB_NAME"):
            db_url = (
                f"postgresql+asyncpg://{app_config.get('DB_USER')}:{app_config.get('DB_PASSWORD')}"
                f"@{app_config.get('DB_HOST')}:{app_config.get('DB_PORT')}/{app_config.get('DB_NAME')}"
            )
        else:
            db_url = "sqlite+aiosqlite:///app.db"
    return db_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
