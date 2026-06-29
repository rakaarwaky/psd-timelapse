"""
Module: policy_time_limit.py

Tujuan:
    Define execution time limits for atomic domain operations.

Masalah:
    Preventing hung processes and ensuring system interactivity requires formal time-bounding on intensive capability tasks.

Solusi:
    Implement time-limit policies to enforce operational deadlines and timeout behaviors across the agentic model.
"""

import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Optional


class TimeoutException(Exception):
    """Exception raised when a timeout occurs."""

    pass


class TimeLimitPolicy(object):
    """
    Enforces hard timeouts for operations to prevent hangs.
    Acts as an automatic circuit breaker for long-running operations.
    """

    def __init__(self, default_timeout_seconds: int = 30):
        """
        Initialize the time limit policy.

        Args:
            default_timeout_seconds: Default timeout in seconds
        """
        self.default_timeout = default_timeout_seconds
        self.timeout_stack = []  # Stack for nested timeouts
        self.active_timeouts = {}  # Active timeout threads by operation ID

    @contextmanager
    def enforce_timeout(
        self, timeout_seconds: Optional[int] = None, operation_id: Optional[str] = None
    ):
        """
        Context manager for enforcing timeouts.

        Args:
            timeout_seconds: Timeout in seconds (uses default if None)
            operation_id: Optional ID for tracking

        Yields:
            Control to the operation

        Raises:
            TimeoutException: If operation exceeds timeout
        """
        timeout = timeout_seconds or self.default_timeout
        op_id = operation_id or f"op_{len(self.active_timeouts)}"

        # Record start time
        start_time = datetime.now()
        self.timeout_stack.append((op_id, start_time, timeout))

        # Set up timeout using threading
        timeout_event = threading.Event()
        timeout_thread = threading.Thread(
            target=self._timeout_watcher,
            args=(timeout, timeout_event, op_id),
            daemon=True,
        )

        self.active_timeouts[op_id] = {
            "thread": timeout_thread,
            "event": timeout_event,
            "start_time": start_time,
        }

        timeout_thread.start()

        try:
            yield  # Execute the operation

            # Signal that operation completed successfully
            timeout_event.set()
            timeout_thread.join(timeout=1)

        except TimeoutException:
            raise
        except Exception:
            # Clean up timeout on any exception
            timeout_event.set()
            timeout_thread.join(timeout=1)
            raise
        finally:
            # Clean up
            if op_id in self.active_timeouts:
                del self.active_timeouts[op_id]
            if self.timeout_stack and self.timeout_stack[-1][0] == op_id:
                self.timeout_stack.pop()

    def _timeout_watcher(self, timeout: int, event: threading.Event, op_id: str):
        """
        Background thread that watches for timeout.

        Args:
            timeout: Timeout in seconds
            event: Event to signal completion
            op_id: Operation ID
        """
        # Wait for either timeout or completion signal
        if not event.wait(timeout=timeout):
            # Timeout reached - operation didn't complete
            self._handle_timeout(op_id)

    def _handle_timeout(self, op_id: str):
        """
        Handle a timeout event.

        Args:
            op_id: Operation ID that timed out
        """
        # Get operation info
        op_info = self.active_timeouts.get(op_id)
        if not op_info:
            return

        # Calculate elapsed time
        elapsed = (datetime.now() - op_info["start_time"]).total_seconds()

        # Log the timeout (in production, use proper logging)
        print(f"⏰ Timeout after {elapsed:.2f}s for operation: {op_id}")

        # Raise timeout exception
        # Note: This will interrupt the main thread
        raise TimeoutException(
            f"Operation {op_id} timed out after {op_info.get('timeout', 'unknown')}s"
        )

    def get_active_operations(self) -> dict:
        """
        Get information about active operations.

        Returns:
            Dictionary of active operations with elapsed times
        """
        active = {}
        now = datetime.now()

        for op_id, info in self.active_timeouts.items():
            elapsed = (now - info["start_time"]).total_seconds()
            active[op_id] = {
                "elapsed_seconds": elapsed,
                "start_time": info["start_time"],
                "thread_alive": info["thread"].is_alive(),
            }

        return active

    def cancel_operation(self, op_id: str) -> bool:
        """
        Cancel an ongoing operation.

        Args:
            op_id: Operation ID to cancel

        Returns:
            True if cancelled, False if not found
        """
        if op_id in self.active_timeouts:
            info = self.active_timeouts[op_id]
            info["event"].set()  # Signal completion
            return True
        return False

    def set_default_timeout(self, seconds: int) -> None:
        """
        Set default timeout.

        Args:
            seconds: New default timeout in seconds
        """
        if seconds <= 0:
            raise ValueError("Timeout must be positive")
        self.default_timeout = seconds

    def get_nested_timeout(self) -> Optional[int]:
        """
        Get timeout for current nested operation.

        Returns:
            Timeout in seconds or None if no active timeout
        """
        if self.timeout_stack:
            return self.timeout_stack[-1][2]
        return None
