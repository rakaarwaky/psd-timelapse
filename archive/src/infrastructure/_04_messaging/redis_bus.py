"""
Module: redis_bus.py

Tujuan:
    Implementasi Event Bus terdistribusi menggunakan Redis Pub/Sub.

Masalah:
    Koordinasi event antar instance aplikasi atau worker yang berjalan di container terpisah.

Solusi:
    RedisEventBus memanfaatkan fitur Pub/Sub Redis untuk menyiarkan pesan ke seluruh sistem dengan dukungan correlation ID.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, Optional

import redis.asyncio as redis

from .interfaces import EventBus, EventHandler, EventPayload

logger = logging.getLogger(__name__)


class RedisEventBus(EventBus):
    """Implementasi Event Bus dengan Redis Pub/Sub"""

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self.publisher = None
        self.subscriber = None
        self._local_subscribers: Dict[str, set] = {}
        self._channel_prefix = "event:"
        self._running = False

    async def connect(self):
        """Connect ke Redis"""
        self.publisher = await redis.from_url(self.redis_url)
        self.subscriber = await redis.from_url(self.redis_url)
        self._running = True

        # Start listener
        asyncio.create_task(self._listen_messages())

        logger.info("✅ Connected to Redis Event Bus")

    async def disconnect(self):
        """Disconnect dari Redis"""
        self._running = False
        if self.subscriber:
            await self.subscriber.close()
        if self.publisher:
            await self.publisher.close()
        logger.info("❌ Disconnected from Redis Event Bus")

    async def publish(self, event_type: str, data: Any) -> str:
        """Publish event ke Redis"""
        if not self.publisher:
            await self.connect()

        correlation_id = str(uuid.uuid4())
        channel = f"{self._channel_prefix}{event_type}"

        payload = EventPayload(
            event_type=event_type,
            data=data,
            timestamp=datetime.now(),
            correlation_id=correlation_id,
        )

        # Serialize payload
        payload_dict = {
            "event_type": payload.event_type,
            "data": payload.data,
            "timestamp": payload.timestamp.isoformat(),
            "correlation_id": payload.correlation_id,
            "metadata": payload.metadata or {},
        }

        await self.publisher.publish(channel, json.dumps(payload_dict))
        logger.info(f"📢 Published to Redis: {event_type} -> {channel}")

        return correlation_id

    def subscribe(self, event_type: str, handler: EventHandler) -> Callable:
        """Subscribe ke event"""
        if event_type not in self._local_subscribers:
            self._local_subscribers[event_type] = set()

        self._local_subscribers[event_type].add(handler)

        # Subscribe di Redis jika perlu
        asyncio.create_task(self._subscribe_redis(event_type))

        def unsubscribe():
            return self.unsubscribe(event_type, handler)

        logger.info(f"✅ Subscribed to Redis event: {event_type}")
        return unsubscribe

    def unsubscribe(self, event_type: str, handler: EventHandler) -> bool:
        """Unsubscribe dari event"""
        if event_type in self._local_subscribers:
            try:
                self._local_subscribers[event_type].remove(handler)
                if not self._local_subscribers[event_type]:
                    del self._local_subscribers[event_type]
                logger.info(f"❌ Unsubscribed from Redis event: {event_type}")
                return True
            except KeyError:
                pass
        return False

    def clear_subscribers(self, event_type: Optional[str] = None) -> None:
        """Clear subscribers"""
        if event_type:
            self._local_subscribers.pop(event_type, None)
        else:
            self._local_subscribers.clear()

    async def _subscribe_redis(self, event_type: str) -> None:
        """Subscribe ke channel Redis"""
        if self.subscriber:
            channel = f"{self._channel_prefix}{event_type}"
            pubsub = self.subscriber.pubsub()
            await pubsub.subscribe(channel)

    async def _listen_messages(self) -> None:
        """Listen untuk messages dari Redis"""
        if not self.subscriber:
            return

        pubsub = self.subscriber.pubsub()

        # Subscribe ke semua channel yang diperlukan
        for event_type in self._local_subscribers:
            channel = f"{self._channel_prefix}{event_type}"
            await pubsub.subscribe(channel)

        async for message in pubsub.listen():
            if message["type"] == "message":
                await self._handle_redis_message(message)

    async def _handle_redis_message(self, message: Dict) -> None:
        """Handle message dari Redis"""
        try:
            data = json.loads(message["data"])
            channel = message["channel"].decode()
            event_type = channel.replace(self._channel_prefix, "")

            # Recreate payload
            payload = EventPayload(
                event_type=event_type,
                data=data["data"],
                timestamp=datetime.fromisoformat(data["timestamp"]),
                correlation_id=data["correlation_id"],
                metadata=data.get("metadata", {}),
            )

            # Notify local subscribers
            await self._notify_local_subscribers(event_type, payload)

        except Exception as e:
            logger.error(f"Error handling Redis message: {e}")

    async def _notify_local_subscribers(
        self, event_type: str, payload: EventPayload
    ) -> None:
        """Notify local subscribers"""
        handlers = self._local_subscribers.get(event_type, set())

        tasks = []
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    task = asyncio.create_task(handler(payload))
                else:
                    task = asyncio.create_task(asyncio.to_thread(handler, payload))
                tasks.append(task)
            except Exception as e:
                logger.error(f"Error notifying handler: {e}")

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
