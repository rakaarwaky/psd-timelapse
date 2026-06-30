"""
Module: Pattern_CircuitBreaker.py

Purpose:
    Circuit Breaker pattern implementation to prevent cascading failures.

Problem:
    Continuously calling a down service wastes resources and worsens system failure.

Solution:
    Pattern_CircuitBreaker monitors execution failures and opens the circuit (OPEN) if threshold is reached, then tries again (HALF-OPEN) after a certain time interval.
"""

import asyncio
import time
from enum import Enum
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type

from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    logger,
    LogEvent,
)


class CircuitState(Enum):
    CLOSED = "CLOSED"  # Normal operation
    OPEN = "OPEN"  # Circuit is open, fast fail
    HALF_OPEN = "HALF_OPEN"  # Testing if service is back


class CircuitBreakerError(Exception):
    """Exception raised when circuit breaker is open."""

    pass


class CircuitBreaker:
    """State machine for service availability."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,  # seconds
        expected_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exceptions = expected_exceptions

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.success_count = 0
        self.success_threshold = 2
        self.lock = asyncio.Lock()

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        async with self.lock:
            if self.state == CircuitState.OPEN:
                if self._should_try_recovery():
                    self.state = CircuitState.HALF_OPEN
                    logger.warn(
                        "🔌 Circuit breaker moving to HALF_OPEN state",
                        extra={"event": LogEvent.SYSTEM_WARNING},
                    )
                else:
                    raise CircuitBreakerError("Circuit breaker is OPEN")

        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except self.expected_exceptions as e:
            await self._on_failure()
            logger.error(
                f"🔌 Circuit breaker caught exception: {e}",
                extra={"event": LogEvent.SYSTEM_ERROR},
            )
            raise CircuitBreakerError(f"Circuit breaker caught exception: {e}") from e

    def _should_try_recovery(self) -> bool:
        """Check if enough time has passed to try recovery."""
        if self.last_failure_time is None:
            return False
        time_since_failure = time.time() - self.last_failure_time
        return time_since_failure > self.recovery_timeout

    async def _on_success(self):
        """Handle successful call."""
        async with self.lock:
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.success_threshold:
                    self._reset()
                    logger.info(
                        "🔌 Circuit breaker reset to CLOSED state",
                        extra={"event": LogEvent.SYSTEM_INFO},
                    )
            else:
                self.failure_count = 0

    async def _on_failure(self):
        """Handle failed call."""
        async with self.lock:
            self.failure_count += 1
            self.last_failure_time = time.time()

            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.OPEN
                self.success_count = 0
                logger.warn(
                    "🔌 Service still failing, circuit breaker back to OPEN",
                    extra={"event": LogEvent.SYSTEM_WARNING},
                )
            elif self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                logger.error(
                    f"🔌 Circuit breaker TRIGGERED: {self.failure_count} failures",
                    extra={"event": LogEvent.SYSTEM_ERROR},
                )

    def _reset(self):
        """Reset circuit breaker to initial state."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None

    def get_status(self) -> dict:
        """Get current status."""
        return {
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
        }


def circuit_breaker(
    failure_threshold: int = 5,
    recovery_timeout: int = 60,
    expected_exceptions: Tuple[Type[Exception], ...] = (Exception,),
):
    """Decorator to add circuit breaker to async functions."""

    def decorator(func):
        cb = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            expected_exceptions=expected_exceptions,
        )

        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await cb.call(func, *args, **kwargs)

        wrapper.circuit_breaker = cb
        return wrapper
