"""
Module: Adapter_Console_Notify.py

Tujuan:
    Implementasi NotificationPort sederhana berbasis console.

Masalah:
    Notifikasi sistem perlu dikirim tanpa harus selalu bergantung pada infrastruktur eksternal seperti email atau push service.

Solusi:
    Adapter_Console_Notify mencetak notifikasi sistem dan event domain langsung ke stdout/stderr.
"""

import time
from typing import Any

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    DomainEvent,
    EventCallback,
    EventPayload,
    NotificationPort,
)


class AdapterConsoleNotify(NotificationPort, AdapterMixin):
    """
    Adapter that prints notifications to console and maintains subscriptions in memory.
    """

    def __init__(self) -> None:
        self._subscribers: dict[DomainEvent, list[EventCallback]] = {}

    def publish(self, event: DomainEvent, data: dict[str, Any] = None) -> None:  # type: ignore[assignment]
        """Publish event to all subscribers and print to console."""
        payload = EventPayload(event=event, data=data or {}, timestamp=time.time())

        # Print notification
        print(f"[{event.value}] Published")
        if data:
            print(f"  Data: {data}")

        # Notify subscribers
        if event in self._subscribers:
            for callback in self._subscribers[event]:
                try:
                    callback(payload)
                except Exception as e:
                    print(f"Error in subscriber for {event.value}: {e}")

    def subscribe(self, event: DomainEvent, callback: EventCallback) -> None:
        """Add subscriber for an event."""
        if event not in self._subscribers:
            self._subscribers[event] = []
        if callback not in self._subscribers[event]:
            self._subscribers[event].append(callback)

    def unsubscribe(self, event: DomainEvent, callback: EventCallback) -> None:
        """Remove subscriber from an event."""
        if event in self._subscribers:
            try:
                self._subscribers[event].remove(callback)
            except ValueError:
                pass

    def clear_all(self) -> None:
        """Clear all subscriptions."""
        self._subscribers.clear()

    # --- NotificationPort calculate_* contract methods ---

    def calculate_publish(
        self, event: DomainEvent, data: dict[str, Any] = None
    ) -> None:  # type: ignore[assignment]
        """NotificationPort contract: delegate to publish."""
        self.publish(event, data)

    def calculate_subscribe(self, event: DomainEvent, callback: EventCallback) -> None:
        """NotificationPort contract: delegate to subscribe."""
        self.subscribe(event, callback)

    def calculate_unsubscribe(
        self, event: DomainEvent, callback: EventCallback
    ) -> None:
        """NotificationPort contract: delegate to unsubscribe."""
        self.unsubscribe(event, callback)

    def calculate_clear_all(self) -> None:
        """NotificationPort contract: delegate to clear_all."""
        self.clear_all()

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Console Notifier",
            version="1.0.0",
            library_name="Standard Library",
            library_version="N/A",
            capabilities=("notifications", "event_publishing", "subscriptions"),
        )

    def health_check(self) -> bool:
        """Console output is always available."""
        return True
