"""
Module: interfaces.py

Tujuan:
    Definisi kontrak (interface) untuk sistem Event Bus.

Masalah:
    Dibutuhkan standarisasi cara mempublikasikan dan berlangganan event agar implementasi In-Memory dan Redis dapat ditukar.

Solusi:
    Mendefinisikan abstract base class EventBus dan dataclass EventPayload.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, Optional


@dataclass
class EventPayload:
    """Payload untuk event"""

    event_type: str
    data: Any
    timestamp: datetime
    correlation_id: str
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


EventHandler = Callable[[EventPayload], None]


class EventBus(ABC):
    """Interface untuk Event Bus"""

    @abstractmethod
    def publish(self, event_type: str, data: Any) -> str:
        """Publish event ke bus"""
        pass

    @abstractmethod
    def subscribe(self, event_type: str, handler: EventHandler) -> Callable:
        """Subscribe ke event tertentu"""
        pass

    @abstractmethod
    def unsubscribe(self, event_type: str, handler: EventHandler) -> bool:
        """Unsubscribe handler dari event"""
        pass

    @abstractmethod
    def clear_subscribers(self, event_type: Optional[str] = None) -> None:
        """Clear semua subscribers"""
        pass
