"""
Module: database_manager.py

Tujuan:
    Manajemen koneksi database async dan session factory.

Masalah:
    Kebutuhan akan pooling koneksi yang efisien dan akses session yang thread-safe untuk operasi async.

Solusi:
    Implementasi DatabaseManager (Singleton) yang mengelola AsyncEngine and async_sessionmaker dengan konfigurasi pool yang dinamis.
"""

from typing import AsyncGenerator, Optional

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Import from Platform
from src.infrastructure._01_platform._01_config import config
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    Logger_Structured,
)

logger = Logger_Structured(__name__)


class DatabaseManager:
    """
    Manager for Connection Pool (The Taxi Fleet).
    Creates and manages async engine and sessions.
    """

    def __init__(self):
        self.engine: Optional[AsyncEngine] = None
        self.session_factory: Optional[async_sessionmaker] = None
        # Lazy initialization - do NOT setup pool here
        # self._setup_connection_pool()

    def initialize(self):
        """Setup connection pool with standby connections."""
        if self.engine:
            return  # Already initialized

        logger.info(
            f"🚕 Setting up Connection Pool: {config.get('DB_POOL_SIZE')} standby..."
        )

        # Construct database URL from config or fallback to SQLite for MVP.
        # `DB_URL` is optional in current settings schema, so it may be absent.
        db_url = config.get("DB_URL", "")
        if not db_url:
            # Fallback to Postgres if legacy config is used
            if config.get("DB_USER") and config.get("DB_NAME"):
                db_url = (
                    f"postgresql+asyncpg://{config.get('DB_USER')}:{config.get('DB_PASSWORD')}"
                    f"@{config.get('DB_HOST')}:{config.get('DB_PORT')}/{config.get('DB_NAME')}"
                )
            else:
                db_url = "sqlite+aiosqlite:///app.db"
                logger.info("Using SQLite fallback for MVP")

        if "sqlite" in db_url:
            self.engine = create_async_engine(db_url, echo=config.get("DEBUG", False))
        else:
            pool_args = {
                "pool_size": config.get("DB_POOL_SIZE", 5),
                "max_overflow": config.get("DB_MAX_OVERFLOW", 10),
                "pool_timeout": config.get("DB_POOL_TIMEOUT", 30),
                "pool_recycle": config.get("DB_POOL_RECYCLE", 1800),
                "pool_pre_ping": True,
                "echo": config.get("DEBUG", False),
            }
            self.engine = create_async_engine(db_url, **pool_args)

        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        logger.info(
            f"✅ Connection Pool ready: {config.get('DB_POOL_SIZE')} connections standby"
        )

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Borrow a session from the pool (like borrowing a taxi)."""
        if not self.session_factory:
            raise RuntimeError("DatabaseManager not initialized")

        session = self.session_factory()
        try:
            logger.debug("🚕 Borrowing session from pool...")
            yield session
        finally:
            await session.close()
            logger.debug("🚕 Returning session to pool")

    def get_pool_status(self) -> dict:
        """Get the status of the taxi fleet."""
        if not self.engine:
            return {"status": "Engine not initialized"}

        pool = self.engine.pool
        return {
            "status": "active",
            "pool_size": config.get("DB_POOL_SIZE"),
            "max_overflow": config.get("DB_MAX_OVERFLOW"),
            "checked_in": pool.checkedin() if hasattr(pool, "checkedin") else "N/A",
            "checked_out": pool.checkedout() if hasattr(pool, "checkedout") else "N/A",
        }

    async def close(self):
        """Close all connections in the pool."""
        if self.engine:
            await self.engine.dispose()
            logger.info("🚕 All connections returned and pool closed")


# Singleton
db_manager = DatabaseManager()
