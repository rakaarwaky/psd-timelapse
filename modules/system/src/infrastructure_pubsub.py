"""
Module: pubsub.py

Purpose:
    Implement Publish/Subscribe pattern with wildcard/pattern support.

Problem:
    The system requires message distribution based on specific topics with history and pattern matching (e.g., 'render.*').

Solution:
    PubSub class manages subscriber lists per topic, supports pattern matching, and stores latest message history.
"""
import asyncio
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, List, Set

from src.infrastructure._01_platform._01_config import config
from src.infrastructure._01_platform._02_observability import Logger_Structured

logger = Logger_Structured(__name__)


@dataclass
class Message:
    """Message for Pub/Sub"""

    topic: str
    data: Any
    timestamp: datetime
    message_id: str
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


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
        self._message_history: Dict[str, List[Message]] = {}
        self._max_history = 1000 # Default safe value
        self._lock = asyncio.Lock()
        
    def initialize(self):
        self._max_history = config.get('MESSAGING_PUBSUB_HISTORY', 1000)
        logger.info(
            "Pub/Sub system initialized",
            extra={
                "max_history": self._max_history,
                "system": "pubsub"
            }
        )

    async def publish(self, topic: str, data: Any) -> str:
        """Publish message to topic"""
        message_id = str(uuid.uuid4())

        message = Message(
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
                        "remaining_messages": len(self._message_history[topic])
                    }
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
                "timestamp": message.timestamp.isoformat()
            }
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
                "total_subscribers_for_topic": len(self._topics[topic])
            }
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
                "total_pattern_subscribers": len(self._pattern_subscriptions[pattern])
            }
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

    async def _deliver_message(self, callback: Callable, message: Message) -> None:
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
                    "timestamp": message.timestamp.isoformat()
                }
            )

    def get_message_history(self, topic: str, limit: int = 10) -> List[Message]:
        """Get history messages for topic"""
        history = self._message_history.get(topic, [])[-limit:]
        logger.debug(
            f"Retrieved message history for topic '{topic}'",
            extra={
                "topic": topic,
                "limit": limit,
                "returned_count": len(history)
            }
        )
        return history

    def get_stats(self) -> Dict[str, Any]:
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
            "max_history": self._max_history
        }
        
        logger.debug(
            "Pub/Sub statistics retrieved",
            extra={"stats": stats}
        )
        return stats
