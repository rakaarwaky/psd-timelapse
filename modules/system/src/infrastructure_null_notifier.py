"""
Module: null_notifier.py

Tujuan:
    Menyediakan implementasi Null Object untuk NotificationPort.
"""

from typing import Optional

from modules.shared.src.common.contract_adapter_port import NotificationPort
# UNRESOLVED: EventCallback, EventName, EventPayload — no modules.* equivalent found (src.core._01_taxonomy._05_contracts._01_ports.system.notification_port only)
from modules.system.src.contract_interfaces import EventPayload
from modules.shared.src.common.contract_adapter_port import NotificationPort
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import EventCallback, EventName  # UNRESOLVED


class NullNotifier(NotificationPort):
    """
    Null Object Pattern implementation for NotificationPort.
    Used when no actual notification service is required or configured.
    """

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
