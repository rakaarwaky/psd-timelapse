"""
Module: transaction_manager.py

Tujuan:
    Penegakan prinsip ACID dalam transaksi database.

Masalah:
    Menjamin operasi database bersifat atomik ("All or Nothing") untuk mencegah data korup saat terjadi error tengah jalan.

Solusi:
    Implementasi TransactionManager dengan context manager transaction and decorator @transactional untuk rollback otomatis.
"""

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
