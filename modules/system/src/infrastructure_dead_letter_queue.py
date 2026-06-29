"""
Module: dead_letter_queue.py

Purpose:
    Handling messages that fail to process multiple times (Dead Letter Queue).

Problem:
    Messages that continuously fail to process can clog the system or cause endless error loops.

Solution:
    This system moves 'poisonous' messages to special storage for further analysis without stopping other message flows.
"""

import asyncio
import logging
import traceback
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class DLQMessage:
    """Message in Dead Letter Queue"""

    id: str
    original_message: Any
    error: str
    stack_trace: str
    failed_at: datetime
    failed_attempts: int
    source_queue: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    retried_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    resolution: Optional[str] = None


@dataclass
class DLQStats:
    """DLQ Statistics"""

    total_messages: int = 0
    pending_messages: int = 0
    retried_messages: int = 0
    resolved_messages: int = 0
    avg_failures_per_message: float = 0.0


class DeadLetterQueue:
    """Dead Letter Queue Implementation"""

    def __init__(self, name: str = "default_dlq"):
        self.name = name
        self._messages: Dict[str, DLQMessage] = {}
        self._lock = asyncio.Lock()
        self._stats = DLQStats()
        self._retry_handlers: List[Callable] = []

        logger.info(f"💀 Dead Letter Queue '{name}' initialized")

    async def add_failed_message(
        self,
        original_message: Any,
        error: Exception,
        source_queue: str,
        failed_attempts: int = 1,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add failed message to DLQ"""
        message_id = str(uuid.uuid4())

        dlq_message = DLQMessage(
            id=message_id,
            original_message=original_message,
            error=str(error),
            stack_trace=traceback.format_exc(),
            failed_at=datetime.now(),
            failed_attempts=failed_attempts,
            source_queue=source_queue,
            metadata=metadata or {},
        )

        async with self._lock:
            self._messages[message_id] = dlq_message
            self._stats.total_messages += 1
            self._stats.pending_messages += 1

            # Update average failures
            self._update_average_failures(failed_attempts)

        logger.warning(f"💀 Message moved to DLQ '{self.name}': {message_id}")
        logger.debug(f"💀 Error: {error}")

        # Trigger alert if needed
        await self._trigger_alert(dlq_message)

        return message_id

    async def retry_message(self, message_id: str) -> bool:
        """Retry message from DLQ"""
        async with self._lock:
            if message_id not in self._messages:
                return False

            message = self._messages[message_id]
            message.retried_at = datetime.now()

            self._stats.retried_messages += 1

        logger.info(f"🔄 Retrying DLQ message {message_id} from {message.source_queue}")

        # Call retry handlers
        for handler in self._retry_handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(message)
                else:
                    handler(message)
            except Exception as e:
                logger.error(f"Error in DLQ retry handler: {e}")

        # Remove from DLQ after retry
        await self.remove_message(message_id, resolution="retried")

        return True

    async def retry_all(self, max_retries: int = 100) -> Dict[str, Any]:
        """Retry all messages in DLQ"""
        async with self._lock:
            message_ids = list(self._messages.keys())[:max_retries]

        results = {"success": 0, "failed": 0, "details": []}

        for message_id in message_ids:
            try:
                success = await self.retry_message(message_id)
                if success:
                    results["success"] += 1
                    results["details"].append({"id": message_id, "status": "retried"})
                else:
                    results["failed"] += 1
                    results["details"].append({"id": message_id, "status": "failed"})
            except Exception as e:
                results["failed"] += 1
                results["details"].append(
                    {"id": message_id, "status": "error", "error": str(e)}
                )

        logger.info(f"🔄 Retried {results['success']} messages from DLQ")
        return results

    async def remove_message(self, message_id: str, resolution: str = "manual") -> bool:
        """Remove message from DLQ"""
        async with self._lock:
            if message_id in self._messages:
                message = self._messages.pop(message_id)
                message.resolved_at = datetime.now()
                message.resolution = resolution

                self._stats.pending_messages -= 1
                self._stats.resolved_messages += 1

                logger.info(f"🧹 Removed message {message_id} from DLQ: {resolution}")
                return True

        return False

    async def inspect_message(self, message_id: str) -> Optional[DLQMessage]:
        """Inspect message in DLQ"""
        return self._messages.get(message_id)

    def get_messages(
        self,
        limit: int = 100,
        source_queue: Optional[str] = None,
        unresolved_only: bool = True,
    ) -> List[DLQMessage]:
        """Get messages from DLQ"""
        messages = list(self._messages.values())

        # Filter
        if source_queue:
            messages = [m for m in messages if m.source_queue == source_queue]

        if unresolved_only:
            messages = [m for m in messages if m.resolved_at is None]

        # Sort by failed_at (newest first)
        messages.sort(key=lambda m: m.failed_at, reverse=True)

        return messages[:limit]

    def get_stats(self) -> DLQStats:
        """Get DLQ statistics"""
        return DLQStats(
            total_messages=self._stats.total_messages,
            pending_messages=self._stats.pending_messages,
            retried_messages=self._stats.retried_messages,
            resolved_messages=self._stats.resolved_messages,
            avg_failures_per_message=self._stats.avg_failures_per_message,
        )

    def add_retry_handler(self, handler: Callable) -> None:
        """Add handler for retry events"""
        self._retry_handlers.append(handler)

    def _update_average_failures(self, new_failures: int):
        """Update average failures per message"""
        total_messages = self._stats.total_messages

        if total_messages == 1:
            self._stats.avg_failures_per_message = new_failures
        else:
            # Exponential moving average
            alpha = 0.1
            self._stats.avg_failures_per_message = (
                alpha * new_failures
                + (1 - alpha) * self._stats.avg_failures_per_message
            )

    async def _trigger_alert(self, message: DLQMessage):
        """Trigger alert for message in DLQ"""
        # Implement alert system (email, Slack, etc)
        alert_threshold = 10

        if message.failed_attempts >= alert_threshold:
            logger.error(
                f"🚨 HIGH ALERT: Message {message.id} failed {message.failed_attempts} times! "
                f"Source: {message.source_queue}, Error: {message.error[:100]}..."
            )

        # Alert jika banyak messages di DLQ
        if self._stats.pending_messages >= 50:
            logger.warning(
                f"⚠️ DLQ '{self.name}' has {self._stats.pending_messages} pending messages"
            )

    async def clear(self, resolved_only: bool = False) -> int:
        """Clear messages from DLQ"""
        async with self._lock:
            if resolved_only:
                # Remove only those already resolved
                to_remove = []
                for msg_id, message in self._messages.items():
                    if message.resolved_at is not None:
                        to_remove.append(msg_id)

                for msg_id in to_remove:
                    del self._messages[msg_id]

                count = len(to_remove)
            else:
                # Remove all
                count = len(self._messages)
                self._messages.clear()
                self._stats = DLQStats()

        logger.info(f"🧹 Cleared {count} messages from DLQ")
        return count
