"""System capability implementation."""

import asyncio
import uuid
from collections import deque
from datetime import datetime
from typing import Callable, Deque, Dict, List, Optional, Set

from modules.shared.src.common.taxonomy_common_vo import (
    ConfigDataVO,
    CountVO,
    MessageVO,
    ToggleVO,
)
from modules.shared.src.common.taxonomy_config_vo import config
from modules.shared.src.common.taxonomy_logging_utility_vo import Logger_Structured
from modules.shared.src.system.contract_system_services_protocol import QueuePort
from modules.shared.src.system.taxonomy_job_execution_vo import (
    PubSubMessageVO,
    QueueMessageVO,
    QueueStatsVO,
    QueueStatus,
)

logger = Logger_Structured(__name__)

class Queue(QueuePort):
    """FIFO Queue Implementation with retry mechanism"""

    def __init__(self, name: str = "default", max_size: int = 10000):
        self.name = name
        self.max_size = max_size
        self._queue: Deque[QueueMessageVO] = deque(maxlen=max_size)
        self._processing: Dict[str, QueueMessageVO] = {}
        self._completed: List[QueueMessageVO] = []
        self._failed: List[QueueMessageVO] = []
        self._lock = asyncio.Lock()
        self._stats = QueueStatsVO()

        logger.info(
            f"Queue '{name}' initialized",
            extra={"queue_name": name, "max_size": max_size, "system": "queue"},
        )

    def emit(self, event_name: MessageVO, payload: object) -> ToggleVO:
        """NotificationPort: emit a message to the queue."""
        asyncio.get_event_loop().create_task(self.enqueue(payload))
        return ToggleVO(value=True)

    def subscribe(self, event_name: MessageVO, callback: object) -> ToggleVO:
        """NotificationPort: subscribe is a no-op for queue-based notification."""
        return ToggleVO(value=True)

    async def enqueue(self, data: object, **kwargs) -> str:
        """Add message to queue"""
        message_id = str(uuid.uuid4())

        message = QueueMessageVO(
            id=message_id,
            data=data,
            timestamp=datetime.now(),
            max_retries=kwargs.get("max_retries", 3),
            retry_delay=kwargs.get("retry_delay", 1000),
            metadata=kwargs.get("metadata", {}),
        )

        async with self._lock:
            if len(self._queue) >= self.max_size:
                error_msg = f"Queue '{self.name}' is full"
                logger.error(
                    error_msg,
                    extra={
                        "queue_name": self.name,
                        "message_id": message_id,
                        "current_size": len(self._queue),
                        "max_size": self.max_size,
                    },
                )
                raise Exception(error_msg)

            self._queue.append(message)
            self._stats.total_messages += 1
            self._stats.pending_messages += 1

        logger.info(
            f"Enqueued message to '{self.name}'",
            extra={
                "queue_name": self.name,
                "message_id": message_id,
                "pending_messages": self._stats.pending_messages,
                "total_messages": self._stats.total_messages,
                "max_retries": message.max_retries,
                "data_type": type(data).__name__,
                "timestamp": message.timestamp.isoformat(),
            },
        )
        return message_id

    async def dequeue(self) -> Optional[QueueMessageVO]:
        """Get message from queue"""
        async with self._lock:
            if not self._queue:
                logger.debug(
                    f"Queue '{self.name}' is empty",
                    extra={
                        "queue_name": self.name,
                        "pending_messages": self._stats.pending_messages,
                    },
                )
                return None

            message = self._queue.popleft()
            message.status = QueueStatus.PROCESSING
            message.attempt += 1

            self._processing[message.id] = message
            self._stats.pending_messages -= 1
            self._stats.processing_messages += 1

        logger.debug(
            f"Dequeued message from '{self.name}'",
            extra={
                "queue_name": self.name,
                "message_id": message.id,
                "attempt": message.attempt,
                "pending_messages": self._stats.pending_messages,
                "processing_messages": self._stats.processing_messages,
            },
        )
        return message

    async def acknowledge(self, message_id: str) -> bool:
        """Acknowledge message successfully processed"""
        async with self._lock:
            if message_id not in self._processing:
                logger.warning(
                    f"Message not found in processing: {message_id}",
                    extra={
                        "queue_name": self.name,
                        "message_id": message_id,
                        "processing_count": len(self._processing),
                    },
                )
                return False

            message = self._processing.pop(message_id)
            message.status = QueueStatus.COMPLETED
            message.processed_at = datetime.now()

            processing_time = (message.processed_at - message.timestamp).total_seconds()

            self._completed.append(message)
            self._stats.processing_messages -= 1
            self._stats.completed_messages += 1

            # Update average processing time
            if self._stats.completed_messages > 0:
                total_time = self._stats.average_processing_time * (
                    self._stats.completed_messages - 1
                )
                self._stats.average_processing_time = (
                    total_time + processing_time
                ) / self._stats.completed_messages

        logger.info(
            f"Message acknowledged in '{self.name}'",
            extra={
                "queue_name": self.name,
                "message_id": message_id,
                "attempt": message.attempt,
                "processing_time_seconds": processing_time,
                "completed_messages": self._stats.completed_messages,
                "average_processing_time": self._stats.average_processing_time,
            },
        )
        return True

    async def fail(self, message_id: str, error: str, retry: bool = True) -> bool:
        """Mark message as failed"""
        async with self._lock:
            if message_id not in self._processing:
                logger.warning(
                    f"Message not found in processing: {message_id}",
                    extra={"queue_name": self.name, "message_id": message_id},
                )
                return False

            message = self._processing.pop(message_id)
            message.error = error

            self._stats.processing_messages -= 1

            if retry and message.attempt < message.max_retries:
                # Retry message
                message.status = QueueStatus.PENDING
                self._queue.append(message)
                self._stats.pending_messages += 1

                logger.warning(
                    f"Message failed, scheduled for retry in '{self.name}'",
                    extra={
                        "queue_name": self.name,
                        "message_id": message_id,
                        "attempt": message.attempt,
                        "max_retries": message.max_retries,
                        "retry_delay_ms": message.retry_delay,
                        "error": error,
                        "next_attempt": message.attempt + 1,
                    },
                )
            else:
                # Final failure
                message.status = QueueStatus.FAILED
                self._failed.append(message)
                self._stats.failed_messages += 1

                logger.error(
                    f"Message failed permanently in '{self.name}'",
                    extra={
                        "queue_name": self.name,
                        "message_id": message_id,
                        "attempt": message.attempt,
                        "max_retries": message.max_retries,
                        "error": error,
                        "total_failed": self._stats.failed_messages,
                    },
                )

        return True

    def get_stats(self) -> ConfigDataVO:
        """Get queue statistics as serializable configuration data."""
        data = {
            "total_messages": self._stats.total_messages,
            "pending_messages": self._stats.pending_messages,
            "processing_messages": self._stats.processing_messages,
            "completed_messages": self._stats.completed_messages,
            "failed_messages": self._stats.failed_messages,
            "average_processing_time": self._stats.average_processing_time,
        }
        logger.debug(
            f"Queue statistics retrieved for '{self.name}'",
            extra={"queue_name": self.name, "stats": data},
        )
        return ConfigDataVO(data=data)

    def get_pending_count(self) -> CountVO:
        """Get count of pending messages."""
        return CountVO(value=len(self._queue))

    def get_processing_count(self) -> CountVO:
        """Get count of messages being processed."""
        return CountVO(value=len(self._processing))
class Subscription:
    """Subscription representation"""

    def __init__(self, unsubscribe_callback: Callable):
        self._unsubscribe_callback = unsubscribe_callback
        self._active = True

    def unsubscribe(self) -> bool:
        """Unsubscribe from topic"""
        if self._active:
            self._active = False
            self._unsubscribe_callback()
            return True
        return False

    @property
    def active(self) -> bool:
        """Check if subscription is still active"""
        return self._active
class PubSub:
    """Publish/Subscribe Pattern Implementation"""

    def __init__(self):
        self._topics: Dict[str, Set[Callable]] = {}
        self._pattern_subscriptions: Dict[str, Set[Callable]] = {}
        self._message_history: Dict[str, List[PubSubMessageVO]] = {}
        self._max_history = 1000  # Default safe value
        self._lock = asyncio.Lock()

    def initialize(self):
        self._max_history = config.get("MESSAGING_PUBSUB_HISTORY", 1000)
        logger.info(
            "Pub/Sub system initialized",
            extra={"max_history": self._max_history, "system": "pubsub"},
        )

    async def publish(self, topic: str, data: object) -> str:
        """Publish message to topic"""
        message_id = str(uuid.uuid4())

        message = PubSubMessageVO(
            topic=topic, data=data, timestamp=datetime.now(), message_id=message_id
        )

        # Save to history
        async with self._lock:
            if topic not in self._message_history:
                self._message_history[topic] = []
            self._message_history[topic].append(message)

            # Trim history
            if len(self._message_history[topic]) > self._max_history:
                removed_count = len(self._message_history[topic]) - self._max_history
                self._message_history[topic] = self._message_history[topic][
                    -self._max_history :
                ]
                logger.debug(
                    f"Trimmed history for topic '{topic}'",
                    extra={
                        "topic": topic,
                        "removed_messages": removed_count,
                        "remaining_messages": len(self._message_history[topic]),
                    },
                )

        # Get all subscribers for this topic
        subscribers = await self._get_subscribers_for_topic(topic)

        # Send to subscribers
        tasks = []
        for callback in subscribers:
            task = asyncio.create_task(self._deliver_message(callback, message))
            tasks.append(task)

        # Run asynchronously
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        logger.info(
            f"Published to topic '{topic}'",
            extra={
                "topic": topic,
                "message_id": message_id,
                "subscriber_count": len(subscribers),
                "data_type": type(data).__name__,
                "timestamp": message.timestamp.isoformat(),
            },
        )
        return message_id

    def subscribe(self, topic: str, callback: Callable) -> Subscription:
        """Subscribe to a specific topic"""
        if topic not in self._topics:
            self._topics[topic] = set()

        self._topics[topic].add(callback)

        def unsubscribe():
            if topic in self._topics:
                self._topics[topic].discard(callback)
                if not self._topics[topic]:
                    del self._topics[topic]

        logger.info(
            f"Subscribed to topic: {topic}",
            extra={
                "topic": topic,
                "callback_type": callback.__class__.__name__,
                "total_subscribers_for_topic": len(self._topics[topic]),
            },
        )
        return Subscription(unsubscribe)

    def subscribe_pattern(self, pattern: str, callback: Callable) -> Subscription:
        """Subscribe with pattern (e.g., finance.*)"""
        if pattern not in self._pattern_subscriptions:
            self._pattern_subscriptions[pattern] = set()

        self._pattern_subscriptions[pattern].add(callback)

        def unsubscribe():
            if pattern in self._pattern_subscriptions:
                self._pattern_subscriptions[pattern].discard(callback)
                if not self._pattern_subscriptions[pattern]:
                    del self._pattern_subscriptions[pattern]

        logger.info(
            f"Subscribed to pattern: {pattern}",
            extra={
                "pattern": pattern,
                "callback_type": callback.__class__.__name__,
                "total_pattern_subscribers": len(self._pattern_subscriptions[pattern]),
            },
        )
        return Subscription(unsubscribe)

    async def _get_subscribers_for_topic(self, topic: str) -> Set[Callable]:
        """Get all subscribers for a topic"""
        subscribers = set()

        # Exact match
        if topic in self._topics:
            subscribers.update(self._topics[topic])

        # Pattern match
        for pattern, pattern_callbacks in self._pattern_subscriptions.items():
            if self._topic_matches_pattern(topic, pattern):
                subscribers.update(pattern_callbacks)

        return subscribers

    def _topic_matches_pattern(self, topic: str, pattern: str) -> bool:
        """Check if topic matches pattern"""
        if pattern == "*":
            return True

        if pattern.endswith("*"):
            prefix = pattern[:-1]
            return topic.startswith(prefix)

        if pattern.startswith("*"):
            suffix = pattern[1:]
            return topic.endswith(suffix)

        return topic == pattern

    async def _deliver_message(self, callback: Callable, message: PubSubMessageVO) -> None:
        """Deliver message to callback"""
        try:
            if asyncio.iscoroutinefunction(callback):
                await callback(message)
            else:
                # If not async, run in thread pool
                await asyncio.to_thread(callback, message)
        except Exception as e:
            logger.error(
                f"Error delivering message {message.message_id}",
                extra={
                    "message_id": message.message_id,
                    "topic": message.topic,
                    "callback_type": callback.__class__.__name__,
                    "error": str(e),
                    "timestamp": message.timestamp.isoformat(),
                },
            )

    def get_message_history(self, topic: str, limit: int = 10) -> List[PubSubMessageVO]:
        """Get history messages for topic"""
        history = self._message_history.get(topic, [])[-limit:]
        logger.debug(
            f"Retrieved message history for topic '{topic}'",
            extra={"topic": topic, "limit": limit, "returned_count": len(history)},
        )
        return history

    def get_stats(self) -> Dict[str, object]:
        """Get Pub/Sub statistics"""
        stats = {
            "total_topics": len(self._topics),
            "total_patterns": len(self._pattern_subscriptions),
            "total_subscribers": sum(
                len(callbacks) for callbacks in self._topics.values()
            )
            + sum(len(callbacks) for callbacks in self._pattern_subscriptions.values()),
            "total_messages": sum(
                len(messages) for messages in self._message_history.values()
            ),
            "max_history": self._max_history,
        }

        logger.debug("Pub/Sub statistics retrieved", extra={"stats": stats})
        return stats


# ---- from infrastructure_distributed_lock.py ----
