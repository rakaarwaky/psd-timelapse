"""
Module: in_memory_bus.py

Tujuan:
    Implementasi Event Bus sederhana berbasis memori.

Masalah:
    Dibutuhkan mekanisme komunikasi antar-komponen dalam satu proses tanpa overhead network atau ketergantungan pada server eksternal.

Solusi:
    InMemoryEventBus menggunakan set callback internal untuk mendistribusikan event secara asinkron.
"""

import asyncio
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set

from src.infrastructure._01_platform._02_observability import Logger_Structured

from .interfaces import EventBus, EventHandler, EventPayload

logger = Logger_Structured(__name__)


class InMemoryEventBus(EventBus):
    """Implementasi Event Bus in-memory"""

    def __init__(self):
        self._subscribers: Dict[str, Set[EventHandler]] = {}
        self._middlewares: List[Callable] = []
        self._event_history: Dict[str, List[EventPayload]] = {}
        self._lock = asyncio.Lock()

    async def publish_async(self, event_type: str, data: Any) -> str:
        """Publish event secara asynchronous"""
        correlation_id = str(uuid.uuid4())
        await self._publish_async_internal(event_type, data, correlation_id)
        return correlation_id

    def publish(self, event_type: str, data: Any) -> str:
        """Publish event secara synchronous (dengan deteksi async context)"""
        correlation_id = str(uuid.uuid4())

        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                # Jika dalam loop, jalankan async di background
                loop.create_task(
                    self._publish_async_internal(event_type, data, correlation_id)
                )
            else:
                self._publish_sync_internal(event_type, data, correlation_id)
        except RuntimeError:
            self._publish_sync_internal(event_type, data, correlation_id)

        return correlation_id

    def _publish_sync_internal(self, event_type: str, data: Any, correlation_id: str):
        """Logika publish synchronous"""
        payload = EventPayload(
            event_type=event_type,
            data=data,
            timestamp=datetime.now(),
            correlation_id=correlation_id,
        )

        # Update history
        if event_type not in self._event_history:
            self._event_history[event_type] = []
        self._event_history[event_type].append(payload)

        # Kirim ke handlers yang synchronous
        handlers = self._get_handlers_for_event(event_type)
        for handler in handlers:
            try:
                if not asyncio.iscoroutinefunction(handler):
                    handler(payload)
            except Exception as e:
                logger.error(f"Error in sync handler: {e}")

    async def _publish_async_internal(
        self, event_type: str, data: Any, correlation_id: str
    ):
        """Logika publish asynchronous"""
        payload = EventPayload(
            event_type=event_type,
            data=data,
            timestamp=datetime.now(),
            correlation_id=correlation_id,
        )

        async with self._lock:
            if event_type not in self._event_history:
                self._event_history[event_type] = []
            self._event_history[event_type].append(payload)

        handlers = self._get_handlers_for_event(event_type)
        tasks = []
        for handler in handlers:
            tasks.append(self._run_handler(handler, payload))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        logger.info(
            f"Event '{event_type}' published",
            extra={
                "event_type": event_type,
                "correlation_id": correlation_id,
                "handler_count": len(handlers),
                "data_type": type(data).__name__,
            },
        )
        return correlation_id

    def subscribe(self, event_type: str, handler: EventHandler) -> Callable:
        """Subscribe ke event"""

        async def async_wrapper(payload: EventPayload):
            if asyncio.iscoroutinefunction(handler):
                return await handler(payload)
            return handler(payload)

        if event_type not in self._subscribers:
            self._subscribers[event_type] = set()

        self._subscribers[event_type].add(async_wrapper)

        # Return unsubscribe function
        def unsubscribe():
            return self.unsubscribe(event_type, async_wrapper)

        logger.info(
            f"Subscribed to event: {event_type}",
            extra={
                "event_type": event_type,
                "handler_type": handler.__class__.__name__,
                "total_subscribers": len(self._subscribers.get(event_type, set())),
            },
        )
        return unsubscribe

    def unsubscribe(self, event_type: str, handler: EventHandler) -> bool:
        """Unsubscribe handler"""
        if event_type in self._subscribers:
            try:
                self._subscribers[event_type].remove(handler)
                if not self._subscribers[event_type]:
                    del self._subscribers[event_type]
                logger.info(
                    f"Unsubscribed from event: {event_type}",
                    extra={
                        "event_type": event_type,
                        "remaining_subscribers": len(
                            self._subscribers.get(event_type, set())
                        ),
                        "handler_type": handler.__class__.__name__,
                    },
                )
                return True
            except KeyError:
                pass
        return False

    def clear_subscribers(self, event_type: Optional[str] = None) -> None:
        """Clear subscribers"""
        if event_type:
            removed_count = len(self._subscribers.pop(event_type, set()))
            logger.info(
                f"Cleared subscribers for event: {event_type}",
                extra={"event_type": event_type, "removed_count": removed_count},
            )
        else:
            total_count = sum(len(handlers) for handlers in self._subscribers.values())
            self._subscribers.clear()
            logger.info(
                "Cleared all subscribers",
                extra={"total_subscribers_cleared": total_count},
            )

    def add_middleware(self, middleware: Callable) -> None:
        """Tambahkan middleware"""
        self._middlewares.append(middleware)
        logger.info(
            "Middleware added",
            extra={
                "middleware_type": middleware.__class__.__name__,
                "total_middlewares": len(self._middlewares),
            },
        )

    def get_event_history(self, event_type: str, limit: int = 10) -> List[EventPayload]:
        """Dapatkan history event"""
        return self._event_history.get(event_type, [])[-limit:]

    def _get_handlers_for_event(self, event_type: Any) -> Set[EventHandler]:
        """Dapatkan semua handlers untuk event"""
        handlers = set()

        # 1. Exact match (Works for strings and Enums)
        if event_type in self._subscribers:
            handlers.update(self._subscribers[event_type])

        # 2. Pattern match (Only if event_type is a string)
        if isinstance(event_type, str):
            # Wildcard match
            if "*" in self._subscribers:
                handlers.update(self._subscribers["*"])

            # Pattern match (misal: user.*)
            for pattern in self._subscribers:
                if (
                    isinstance(pattern, str)
                    and pattern.endswith("*")
                    and event_type.startswith(pattern[:-1])
                ):
                    handlers.update(self._subscribers[pattern])

        return handlers

    async def _run_handler(self, handler: EventHandler, payload: EventPayload) -> None:
        """Jalankan handler dengan error handling"""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(payload)
            else:
                handler(payload)
        except Exception as e:
            logger.error(
                f"Handler error for event {payload.event_type}: {e}",
                extra={
                    "event_type": payload.event_type,
                    "correlation_id": payload.correlation_id,
                    "error": str(e),
                },
            )

    def get_subscribers_count(self, event_type: str) -> int:
        """Dapatkan jumlah subscriber untuk event tertentu"""
        return len(self._get_handlers_for_event(event_type))

    def get_stats(self) -> Dict[str, Any]:
        """Dapatkan statistik bus"""
        stats = {
            "total_subscribers": sum(
                len(handlers) for handlers in self._subscribers.values()
            ),
            "total_events": sum(len(events) for events in self._event_history.values()),
            "event_types": list(self._subscribers.keys()),
        }

        logger.debug("Event bus statistics retrieved", extra={"stats": stats})
        return stats
