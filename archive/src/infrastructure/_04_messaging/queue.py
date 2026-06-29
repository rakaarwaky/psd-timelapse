"""
Module: queue.py

Tujuan:
    Implementasi antrian FIFO (First-In-First-Out) dengan mekanisme retry.

Masalah:
    Eksekusi tugas berat (seperti rendering video) tidak boleh menghambat request utama dan memerlukan retry otomatis jika gagal.

Solusi:
    Kelas Queue menyediakan penyimpanan pesan thread-safe, status tracking (Pending, Processing, Failed), dan limitasi ukuran antrian.
"""
import asyncio
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Deque, Dict, List, Optional

from src.infrastructure._01_platform._02_observability import Logger_Structured

logger = Logger_Structured(__name__)


class QueueStatus(Enum):
    """Message status in queue"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class QueueMessage:
    """Message in queue"""

    id: str
    data: Any
    timestamp: datetime
    status: QueueStatus = QueueStatus.PENDING
    attempt: int = 0
    max_retries: int = 3
    retry_delay: int = 1000  # ms
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    processed_at: Optional[datetime] = None


@dataclass
class QueueStats:
    """Queue Statistics"""

    total_messages: int = 0
    pending_messages: int = 0
    processing_messages: int = 0
    completed_messages: int = 0
    failed_messages: int = 0
    average_processing_time: float = 0.0


class Queue:
    """FIFO Queue Implementation with retry mechanism"""

    def __init__(self, name: str = "default", max_size: int = 10000):
        self.name = name
        self.max_size = max_size
        self._queue: Deque[QueueMessage] = deque(maxlen=max_size)
        self._processing: Dict[str, QueueMessage] = {}
        self._completed: List[QueueMessage] = []
        self._failed: List[QueueMessage] = []
        self._lock = asyncio.Lock()
        self._stats = QueueStats()
        
        logger.info(
            f"Queue '{name}' initialized",
            extra={
                "queue_name": name,
                "max_size": max_size,
                "system": "queue"
            }
        )

    async def enqueue(self, data: Any, **kwargs) -> str:
        """Add message to queue"""
        message_id = str(uuid.uuid4())

        message = QueueMessage(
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
                        "max_size": self.max_size
                    }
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
                "timestamp": message.timestamp.isoformat()
            }
        )
        return message_id

    async def dequeue(self) -> Optional[QueueMessage]:
        """Get message from queue"""
        async with self._lock:
            if not self._queue:
                logger.debug(
                    f"Queue '{self.name}' is empty",
                    extra={
                        "queue_name": self.name,
                        "pending_messages": self._stats.pending_messages
                    }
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
                "processing_messages": self._stats.processing_messages
            }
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
                        "processing_count": len(self._processing)
                    }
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
                total_time = self._stats.average_processing_time * (self._stats.completed_messages - 1)
                self._stats.average_processing_time = (total_time + processing_time) / self._stats.completed_messages

        logger.info(
            f"Message acknowledged in '{self.name}'",
            extra={
                "queue_name": self.name,
                "message_id": message_id,
                "attempt": message.attempt,
                "processing_time_seconds": processing_time,
                "completed_messages": self._stats.completed_messages,
                "average_processing_time": self._stats.average_processing_time
            }
        )
        return True

    async def fail(self, message_id: str, error: str, retry: bool = True) -> bool:
        """Mark message as failed"""
        async with self._lock:
            if message_id not in self._processing:
                logger.warning(
                    f"Message not found in processing: {message_id}",
                    extra={
                        "queue_name": self.name,
                        "message_id": message_id
                    }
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
                        "next_attempt": message.attempt + 1
                    }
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
                        "total_failed": self._stats.failed_messages
                    }
                )

        return True

    def get_stats(self) -> QueueStats:
        """Get queue statistics"""
        logger.debug(
            f"Queue statistics retrieved for '{self.name}'",
            extra={
                "queue_name": self.name,
                "stats": {
                    "total_messages": self._stats.total_messages,
                    "pending_messages": self._stats.pending_messages,
                    "processing_messages": self._stats.processing_messages,
                    "completed_messages": self._stats.completed_messages,
                    "failed_messages": self._stats.failed_messages,
                    "average_processing_time": self._stats.average_processing_time
                }
            }
        )
        return self._stats

    def get_pending_count(self) -> int:
        """Get count of pending messages"""
        return len(self._queue)

    def get_processing_count(self) -> int:
        """Get count of messages being processed"""
        return len(self._processing)
