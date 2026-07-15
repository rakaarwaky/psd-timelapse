"""
Purpose: Merged persistence concern — database manager, transaction manager, and connection pool manager.
"""

from __future__ import annotations


# ---- from infrastructure_database_manager.py ----


from typing import AsyncGenerator, Optional

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Import from Platform
from modules.system.src.infrastructure_env import config
from modules.system.src.infrastructure_structured_logger import Logger_Structured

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


# ---- from infrastructure_transaction_manager.py ----


import asyncio
import logging
from contextlib import asynccontextmanager
from functools import wraps
from typing import Any, Callable, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .pool_manager import pool_manager

logger = logging.getLogger(__name__)


class TransactionError(Exception):
    """Custom exception for transaction failures."""

    pass


class TransactionManager:
    """
    Manager for ACID Transactions - All or Nothing.
    Provides decorators and context managers for safe DB operations.
    """

    def __init__(self):
        self.session: Optional[AsyncSession] = None
        self.nested_level = 0
        self.timeout = 30

    @asynccontextmanager
    async def transaction(self, client_id: str = "system"):
        """Context manager for explicit transactions."""
        async with pool_manager.acquire_connection(client_id) as session:
            self.session = session

            try:
                await self._begin_transaction()
                logger.info("💼 Transaction started")

                yield self

                await self._commit_transaction()
                logger.info("💼 Transaction committed")

            except Exception as e:
                await self._rollback_transaction()
                logger.error(f"💼 Transaction rolled back: {e}")
                raise TransactionError(f"Transaction failed: {e}") from e

            finally:
                self.session = None

    async def _begin_transaction(self):
        """Begin a transaction with isolation level."""
        if not self.session:
            raise TransactionError("No active session")
        await self.session.execute(
            text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
        )
        await self.session.begin()
        self.nested_level += 1

    async def _commit_transaction(self):
        """Commit the current transaction."""
        if not self.session:
            raise TransactionError("No active session")
        try:
            await self.session.commit()
            self.nested_level = max(0, self.nested_level - 1)
        except Exception:
            await self._rollback_transaction()
            raise

    async def _rollback_transaction(self):
        """Rollback the current transaction."""
        if not self.session:
            return
        try:
            await self.session.rollback()
            self.nested_level = max(0, self.nested_level - 1)
        except Exception as e:
            logger.error(f"Rollback error: {e}")
            raise

    async def execute_with_retry(
        self, operation: Callable, max_retries: int = 3, backoff_factor: float = 0.5
    ) -> Any:
        """Execute an operation with retry logic."""
        last_exception = None

        for attempt in range(max_retries):
            try:
                return await operation()
            except Exception as e:
                last_exception = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    wait_time = backoff_factor * (2**attempt)
                    logger.info(f"Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)

        raise TransactionError(
            f"Operation failed after {max_retries} attempts"
        ) from last_exception


def transactional(func):
    """
    Decorator to wrap a function in a transaction.
    Usage:
        @transactional
        async def my_db_operation(transaction: TransactionManager = None):
            await transaction.session.execute(...)
    """

    @wraps(func)
    async def wrapper(*args, **kwargs):
        transaction_manager = TransactionManager()
        async with transaction_manager.transaction():
            kwargs["transaction"] = transaction_manager
            return await func(*args, **kwargs)

    return wrapper


# ---- from infrastructure_pool_manager.py ----


import asyncio
from contextlib import asynccontextmanager
from typing import Dict

from sqlalchemy.ext.asyncio import AsyncSession

# Import from Platform
from modules.system.src.infrastructure_structured_logger import (
    Logger_Structured,
)


logger = Logger_Structured(__name__)


class ConnectionPoolManager:
    """Advanced pool manager with client tracking and metrics."""

    def __init__(self):
        self.active_connections: Dict[str, AsyncSession] = {}
        self.stats = {
            "borrowed": 0,
            "returned": 0,
            "wait_timeouts": 0,
            "peak_connections": 0,
        }
        self._lock = asyncio.Lock()

    @asynccontextmanager
    async def acquire_connection(self, client_id: str = "default"):
        """Acquire a connection from the pool with tracking."""
        start_time = asyncio.get_event_loop().time()

        async with self._lock:
            session_gen = db_manager.get_session()
            session = await session_gen.__anext__()

            self.active_connections[client_id] = session
            self.stats["borrowed"] += 1
            self.stats["peak_connections"] = max(
                self.stats["peak_connections"], len(self.active_connections)
            )
            logger.info(
                f"🚕 Connection borrowed by {client_id}",
                extra={
                    "client_id": client_id,
                    "active_connections": len(self.active_connections),
                    "stats": self.stats.copy(),
                },
            )

        try:
            yield session
        finally:
            async with self._lock:
                if client_id in self.active_connections:
                    session = self.active_connections.pop(client_id)
                    await session.close()
                    self.stats["returned"] += 1
                    elapsed = asyncio.get_event_loop().time() - start_time
                    logger.info(
                        f"🚕 Connection returned by {client_id} (duration: {elapsed:.2f}s)",
                        extra={
                            "client_id": client_id,
                            "duration_seconds": round(elapsed, 2),
                            "active_connections": len(self.active_connections),
                            "stats": self.stats.copy(),
                        },
                    )

    def get_pool_metrics(self) -> dict:
        """Get pool metrics for monitoring."""
        pool_status = db_manager.get_pool_status()
        metrics = {
            **pool_status,
            "active_clients": len(self.active_connections),
            "stats": self.stats,
            "clients": list(self.active_connections.keys()),
        }
        logger.debug("Pool metrics retrieved", extra={"metrics": metrics})
        return metrics


# Singleton
pool_manager = ConnectionPoolManager()
