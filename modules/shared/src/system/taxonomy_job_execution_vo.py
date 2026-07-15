# PURPOSE: Job execution value objects and enums

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Optional


class QueueStatus(Enum):
    """Message status in queue"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class QueueMessageVO:
    """Message in queue"""

    id: str
    data: object
    timestamp: datetime
    status: QueueStatus = QueueStatus.PENDING
    attempt: int = 0
    max_retries: int = 3
    retry_delay: int = 1000  # ms
    metadata: Dict[str, object] = field(default_factory=dict)
    error: Optional[str] = None
    processed_at: Optional[datetime] = None


@dataclass
class QueueStatsVO:
    """Queue Statistics"""

    total_messages: int = 0
    pending_messages: int = 0
    processing_messages: int = 0
    completed_messages: int = 0
    failed_messages: int = 0
    average_processing_time: float = 0.0


@dataclass
class PubSubMessageVO:
    """Message for Pub/Sub"""

    topic: str
    data: object
    timestamp: datetime
    message_id: str
    metadata: Dict[str, object] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


__all__ = [
    "QueueStatus",
    "QueueMessageVO",
    "QueueStatsVO",
    "PubSubMessageVO",
]
