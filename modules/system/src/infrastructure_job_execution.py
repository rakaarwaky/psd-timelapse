"""Merged concern module: infrastructure_execution. Consolidates: infrastructure_queue, infrastructure_worker, infrastructure_scheduler_service."""

import asyncio
import importlib
import logging
import signal
import time
import uuid
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable, Deque, Dict, List, Optional, Set

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from redis import Redis

from modules.shared.src.system.contract_job_execution_port import JobExecutionPort
from modules.shared.src.common.taxonomy_common_vo import MessageVO, ToggleVO
from modules.shared.src.common.taxonomy_config_vo import config
from modules.shared.src.common.taxonomy_logging_utility import Logger_Structured

logger = Logger_Structured(__name__)


# ---- from infrastructure_queue.py ----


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
class QueueStats:
    """Queue Statistics"""

    total_messages: int = 0
    pending_messages: int = 0
    processing_messages: int = 0
    completed_messages: int = 0
    failed_messages: int = 0
    average_processing_time: float = 0.0


class Queue(JobExecutionPort):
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
            extra={"queue_name": name, "max_size": max_size, "system": "queue"},
        )

    def emit(self, event_name: MessageVO, payload: object) -> ToggleVO:
        """NotificationPort: emit a message to the queue."""
        asyncio.get_event_loop().create_task(self.enqueue(payload))
        return ToggleVO(value=True)

    def subscribe(self, event_name: MessageVO, callback: object) -> ToggleVO:
        """NotificationPort: subscribe is a no-op for queue-based notification."""
        return ToggleVO(value=True)

    async def enqueue(self, data: object, **kwargs) -> str:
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
                        "max_size": self.max_size,
                    },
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
                "timestamp": message.timestamp.isoformat(),
            },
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
                        "pending_messages": self._stats.pending_messages,
                    },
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
                "processing_messages": self._stats.processing_messages,
            },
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
                        "processing_count": len(self._processing),
                    },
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
                total_time = self._stats.average_processing_time * (
                    self._stats.completed_messages - 1
                )
                self._stats.average_processing_time = (
                    total_time + processing_time
                ) / self._stats.completed_messages

        logger.info(
            f"Message acknowledged in '{self.name}'",
            extra={
                "queue_name": self.name,
                "message_id": message_id,
                "attempt": message.attempt,
                "processing_time_seconds": processing_time,
                "completed_messages": self._stats.completed_messages,
                "average_processing_time": self._stats.average_processing_time,
            },
        )
        return True

    async def fail(self, message_id: str, error: str, retry: bool = True) -> bool:
        """Mark message as failed"""
        async with self._lock:
            if message_id not in self._processing:
                logger.warning(
                    f"Message not found in processing: {message_id}",
                    extra={"queue_name": self.name, "message_id": message_id},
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
                        "next_attempt": message.attempt + 1,
                    },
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
                        "total_failed": self._stats.failed_messages,
                    },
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
                    "average_processing_time": self._stats.average_processing_time,
                },
            },
        )
        return self._stats

    def get_pending_count(self) -> int:
        """Get count of pending messages"""
        return len(self._queue)

    def get_processing_count(self) -> int:
        """Get count of messages being processed"""
        return len(self._processing)


# ---- from infrastructure_pubsub.py ----


@dataclass
class Message:
    """Message for Pub/Sub"""

    topic: str
    data: object
    timestamp: datetime
    message_id: str
    metadata: Dict[str, object] = None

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
        self._max_history = 1000  # Default safe value
        self._lock = asyncio.Lock()

    def initialize(self):
        self._max_history = config.get("MESSAGING_PUBSUB_HISTORY", 1000)
        logger.info(
            "Pub/Sub system initialized",
            extra={"max_history": self._max_history, "system": "pubsub"},
        )

    async def publish(self, topic: str, data: object) -> str:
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
                        "remaining_messages": len(self._message_history[topic]),
                    },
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
                "timestamp": message.timestamp.isoformat(),
            },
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
                "total_subscribers_for_topic": len(self._topics[topic]),
            },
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
                "total_pattern_subscribers": len(self._pattern_subscriptions[pattern]),
            },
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
                    "timestamp": message.timestamp.isoformat(),
                },
            )

    def get_message_history(self, topic: str, limit: int = 10) -> List[Message]:
        """Get history messages for topic"""
        history = self._message_history.get(topic, [])[-limit:]
        logger.debug(
            f"Retrieved message history for topic '{topic}'",
            extra={"topic": topic, "limit": limit, "returned_count": len(history)},
        )
        return history

    def get_stats(self) -> Dict[str, object]:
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
            "max_history": self._max_history,
        }

        logger.debug("Pub/Sub statistics retrieved", extra={"stats": stats})
        return stats


# ---- from infrastructure_distributed_lock.py ----


class DistributedLock:
    """Distributed lock implementation using Redis"""

    def __init__(
        self,
        redis_client: Redis,
        lock_name: str,
        timeout: int = 30,
        retry_interval: float = 0.1,
        max_retries: int = 30,
    ):
        self.redis = redis_client
        self.lock_name = f"lock:{lock_name}"
        self.timeout = timeout
        self.retry_interval = retry_interval
        self.max_retries = max_retries
        self.lock_value = str(uuid.uuid4())
        self.logger = Logger_Structured(__name__)

    def acquire(self) -> bool:
        """Acquire distributed lock with retry mechanism"""
        for attempt in range(self.max_retries):
            if self.redis.set(
                self.lock_name, self.lock_value, nx=True, ex=self.timeout
            ):
                self.logger.info(
                    "Lock acquired successfully",
                    extra={
                        "lock_name": self.lock_name,
                        "lock_value": self.lock_value,
                        "attempt": attempt + 1,
                        "timeout": self.timeout,
                    },
                )
                return True

            time.sleep(self.retry_interval)

        self.logger.warning(
            f"Failed to acquire lock after {self.max_retries} attempts",
            extra={"lock_name": self.lock_name, "max_retries": self.max_retries},
        )
        return False

    def release(self) -> bool:
        """Release distributed lock safely using Lua script"""
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """

        _result = self.redis.eval(lua_script, 1, self.lock_name, self.lock_value)
        if _result:
            self.logger.info(
                "Lock released successfully",
                extra={"lock_name": self.lock_name, "lock_value": self.lock_value},
            )
        else:
            self.logger.warning(
                "Failed to release lock (lock expired or not owned)",
                extra={"lock_name": self.lock_name, "lock_value": self.lock_value},
            )

        return bool(_result)

    @contextmanager
    def lock(self):
        """Context manager for distributed lock"""
        acquired = self.acquire()
        if not acquired:
            raise RuntimeError(f"Failed to acquire lock: {self.lock_name}")

        try:
            yield
        finally:
            self.release()


class LockManager:
    """Manager for distributed locks"""

    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.logger = Logger_Structured(__name__)

    @contextmanager
    def lock(
        self,
        lock_name: str,
        timeout: int = 30,
        retry_interval: float = 0.1,
        max_retries: int = 30,
    ):
        """Context manager for distributed lock with simplified interface"""
        distributed_lock = DistributedLock(
            self.redis, lock_name, timeout, retry_interval, max_retries
        )

        with distributed_lock.lock():
            yield


# ---- from infrastructure_worker.py ----


py_logger = logging.getLogger(__name__)


class QueueWorker:
    """Worker to process messages from queue"""

    def __init__(
        self,
        queue: Queue,
        processor: Callable[[object], object],
        worker_name: str = "worker",
        concurrency: int = 1,
        poll_interval: float = 1.0,
        batch_size: int = 1,
    ):
        self.queue = queue
        self.processor = processor
        self.worker_name = worker_name
        self.concurrency = concurrency
        self.poll_interval = poll_interval
        self.batch_size = batch_size

        self._running = False
        self._tasks: List[asyncio.Task] = []
        self._processed_count = 0
        self._failed_count = 0

        # Setup signal handler
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        py_logger.info("Worker '%s' created for queue '%s'", worker_name, queue.name)

    async def start(self) -> None:
        """Start worker"""
        if self._running:
            return

        self._running = True
        py_logger.info(
            "Starting worker '%s' (concurrency: %d)",
            self.worker_name,
            self.concurrency,
        )

        # Create worker tasks
        for i in range(self.concurrency):
            task = asyncio.create_task(
                self._worker_loop(f"{self.worker_name}-{i + 1}"),
                name=f"{self.worker_name}-{i + 1}",
            )
            self._tasks.append(task)

    async def stop(self) -> None:
        """Stop worker"""
        if not self._running:
            return

        self._running = False
        py_logger.info("Stopping worker '%s'...", self.worker_name)

        # Cancel all tasks
        for task in self._tasks:
            if not task.done():
                task.cancel()

        # Wait for tasks to complete
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)

        self._tasks.clear()
        py_logger.info("Worker '%s' stopped", self.worker_name)

    async def _worker_loop(self, worker_id: str) -> None:
        """Main worker loop"""
        py_logger.info("Worker %s started", worker_id)

        while self._running:
            try:
                # Process batch
                for _ in range(self.batch_size):
                    if not self._running:
                        break

                    await self._process_single_message(worker_id)

                # Wait before next poll
                await asyncio.sleep(self.poll_interval)

            except asyncio.CancelledError:
                py_logger.info("Worker %s cancelled", worker_id)
                break
            except Exception as e:
                py_logger.error("Worker %s error: %s", worker_id, e)
                await asyncio.sleep(1)  # Backoff on error

    async def _process_single_message(self, worker_id: str) -> None:
        """Process single message"""
        try:
            # Dequeue message
            message = await self.queue.dequeue()
            if not message:
                return

            py_logger.debug("Worker %s processing message %s", worker_id, message.id)

            start_time = datetime.now()

            try:
                # Run processor
                if asyncio.iscoroutinefunction(self.processor):
                    _result = await self.processor(message.data)
                else:
                    _result = await asyncio.to_thread(self.processor, message.data)

                # Acknowledge message
                await self.queue.acknowledge(message.id)

                processing_time = (datetime.now() - start_time).total_seconds()
                self._processed_count += 1

                py_logger.info(
                    "Worker %s processed %s in %.2fs",
                    worker_id,
                    message.id,
                    processing_time,
                )

            except Exception as e:
                # Mark as failed
                error_msg = str(e)
                await self.queue.fail(message.id, error_msg)
                self._failed_count += 1

                py_logger.error(
                    "Worker %s failed to process %s: %s",
                    worker_id,
                    message.id,
                    error_msg,
                )

        except Exception as e:
            py_logger.error("Worker %s error in processing loop: %s", worker_id, e)

    def _signal_handler(self, signum: int, frame: object) -> None:
        """Handle shutdown signals"""
        py_logger.info("Received signal %d, shutting down...", signum)
        asyncio.create_task(self.stop())

    def get_stats(self) -> dict:
        """Dapatkan statistik worker"""
        return {
            "worker_name": self.worker_name,
            "processed_count": self._processed_count,
            "failed_count": self._failed_count,
            "is_running": self._running,
            "active_tasks": len([t for t in self._tasks if not t.done()]),
        }

    @property
    def is_running(self) -> bool:
        """Cek apakah worker sedang running"""
        return self._running


# ---- from infrastructure_scheduler_service.py ----


class SchedulerService:
    """Main cron job scheduler using APScheduler"""

    def __init__(self, redis_client: Optional[Redis] = None):
        # Initialize config
        self.config = config

        # Lazy Init
        self.redis = redis_client
        self.scheduler = AsyncIOScheduler()
        self.lock_manager = None  # Init later
        self.logger = Logger_Structured(__name__)
        self.jobs_map: Dict[str, Dict[str, object]] = {}

    def initialize(self):
        """Initialize Redis connection and Lock Manager"""
        if self.redis is None:
            from redis import Redis as RedisClient

            self.redis = RedisClient(
                host=self.config.get("REDIS_HOST"),
                port=self.config.get("REDIS_PORT"),
                db=self.config.get("REDIS_DB"),
                password=self.config.get("REDIS_PASSWORD"),
                decode_responses=True,
            )

        self.lock_manager = LockManager(self.redis)

    def start(self):
        """Start the scheduler with registered jobs"""
        # Ensure initialized
        if self.lock_manager is None:
            self.initialize()

        try:
            # Register jobs from configuration
            self._register_jobs()

            # Log schedule map
            self.logger.info(
                "Starting scheduler with registered jobs",
                extra={
                    "total_jobs": len(self.jobs_map),
                    "jobs": list(self.jobs_map.keys()),
                    "schedule_details": self.jobs_map,
                },
            )

            self.scheduler.start()
            self.logger.info("Scheduler started successfully")

        except Exception as e:
            self.logger.error(
                "Failed to start scheduler",
                extra={"error": str(e), "error_type": type(e).__name__},
                exc_info=True,
            )
            raise

    def _register_jobs(self):
        """Register jobs from configuration"""
        # Example: Get job configurations from config
        job_configs = self.config.get("SCHEDULER_JOBS") or {}

        for job_name, job_config in job_configs.items():
            self.add_job(
                job_id=job_name,
                func=self._get_job_function(
                    job_config["module"], job_config["function"]
                ),
                trigger=CronTrigger.from_crontab(job_config["cron_expression"]),
                name=job_config.get("name", job_name),
                args=job_config.get("args", []),
                kwargs=job_config.get("kwargs", {}),
            )

    def _get_job_function(self, module_path: str, func_name: str) -> Callable:
        """Dynamically import job function"""
        module = importlib.import_module(module_path)
        return getattr(module, func_name)

    def add_job(
        self,
        job_id: str,
        func: Callable,
        trigger: CronTrigger,
        name: Optional[str] = None,
        args: Optional[list] = None,
        kwargs: Optional[dict] = None,
    ):
        """Add a job to the scheduler"""
        job = self.scheduler.add_job(
            func=func,
            trigger=trigger,
            id=job_id,
            name=name or job_id,
            args=args or [],
            kwargs=kwargs or {},
            misfire_grace_time=60,
            coalesce=True,
            max_instances=1,
        )

        self.jobs_map[job_id] = {
            "name": job.name,
            "next_run_time": str(job.next_run_time) if job.next_run_time else None,
            "trigger": str(job.trigger),
        }

        self.logger.info(
            "Job registered to scheduler",
            extra={
                "job_id": job_id,
                "job_name": job.name,
                "next_run_time": str(job.next_run_time),
                "trigger": str(job.trigger),
            },
        )

    async def _run_daily_settlement(self):
        """Example job function with distributed lock"""
        lock_name = "daily_settlement"

        try:
            with self.lock_manager.lock(lock_name, timeout=300):
                self.logger.info(
                    "Starting daily settlement job",
                    extra={"lock_name": lock_name, "job_type": "daily_settlement"},
                )

                # Job logic here
                # ...

                self.logger.info(
                    "Daily settlement job completed successfully",
                    extra={"lock_name": lock_name, "job_type": "daily_settlement"},
                )

        except Exception as e:
            self.logger.error(
                "Daily settlement job failed",
                extra={
                    "lock_name": lock_name,
                    "job_type": "daily_settlement",
                    "error": str(e),
                    "error_type": type(e).__name__,
                },
                exc_info=True,
            )
            raise

    def stop(self):
        """Stop the scheduler gracefully"""
        self.logger.info("Stopping scheduler")
        self.scheduler.shutdown(wait=True)
        self.close()
        self.logger.info("Scheduler stopped")

    def close(self):
        """Close Redis connection"""
        if self.redis:
            self.redis.close()
