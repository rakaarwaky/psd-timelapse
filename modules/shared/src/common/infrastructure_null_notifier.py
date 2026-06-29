# Tujuan: Null object implementation for notification port
# Masalah: Need a no-op implementation of NotificationPort for testing and default config
# Solusi: Implement NullNotifier that satisfies NotificationPort interface with no-ops

from typing import Optional
from .contract_ports import NotificationPort

class NullNotifier(NotificationPort):
    def calculate_publish(self, event: EventName, data: Optional[EventPayload] = None) -> None:
        pass

    def publish(self, event: EventName, data: Optional[EventPayload] = None) -> None:
        pass

    def calculate_subscribe(self, event: EventName, callback: EventCallback) -> None:
        pass

    def calculate_unsubscribe(self, event: EventName, callback: EventCallback) -> None:
        pass

    def calculate_clear_all(self) -> None:
        pass
