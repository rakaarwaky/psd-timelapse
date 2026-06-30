"""
Null Object Pattern implementation for NotificationPort.
Used when no actual notification service is required or configured.
"""

from typing import Optional
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import (
    NotificationPort,
    EventName,
    EventPayload,
    EventCallback,
)


class NullNotifier(NotificationPort):
    def calculate_publish(
        self, event: EventName, data: Optional[EventPayload] = None
    ) -> None:
        pass

    def publish(self, event: EventName, data: Optional[EventPayload] = None) -> None:
        pass

    def calculate_subscribe(self, event: EventName, callback: EventCallback) -> None:
        pass

    def calculate_unsubscribe(self, event: EventName, callback: EventCallback) -> None:
        pass

    def calculate_clear_all(self) -> None:
        pass
