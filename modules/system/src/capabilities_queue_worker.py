"""System capability implementation."""

import asyncio
import logging
import signal
from datetime import datetime
from typing import Callable, List

from modules.shared.src.common.taxonomy_common_vo import ConfigDataVO, ToggleVO
from modules.shared.src.system.contract_system_services_protocol import (
    QueuePort,
    QueueWorkerPort,
)

py_logger = logging.getLogger(__name__)

class QueueWorker(QueueWorkerPort):
    """Worker to process messages from queue"""

    def __init__(
        self,
        queue: QueuePort,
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

    def get_stats(self) -> ConfigDataVO:
        """Return worker counters as typed configuration data."""
        return ConfigDataVO(
            data={
                "worker_name": self.worker_name,
                "processed_count": self._processed_count,
                "failed_count": self._failed_count,
                "is_running": self._running,
                "active_tasks": len([t for t in self._tasks if not t.done()]),
            }
        )

    @property
    def is_running(self) -> ToggleVO:
        """Return whether the worker is currently running."""
        return ToggleVO(value=self._running)
