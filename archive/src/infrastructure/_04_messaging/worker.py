"""
Module: worker.py

Purpose:
    Background process (worker) manager for consuming queue.

Problem:
    An entity is needed that actively retrieves messages from the queue and runs them in parallel (concurrency).

Solution:
    QueueWorker runs an asynchronous loop to dequeue messages, call the processor, and perform acknowledge/fail status.
"""

import asyncio
import logging
import signal
from datetime import datetime
from typing import Any, Callable, List

from .queue import Queue

logger = logging.getLogger(__name__)


class QueueWorker:
    """Worker to process messages from queue"""

    def __init__(
        self,
        queue: Queue,
        processor: Callable[[Any], Any],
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

        logger.info(f"👷 Worker '{worker_name}' created for queue '{queue.name}'")

    async def start(self) -> None:
        """Start worker"""
        if self._running:
            return

        self._running = True
        logger.info(
            f"🚀 Starting worker '{self.worker_name}' (concurrency: {self.concurrency})"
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
        logger.info(f"🛑 Stopping worker '{self.worker_name}'...")

        # Cancel all tasks
        for task in self._tasks:
            if not task.done():
                task.cancel()

        # Wait for tasks to complete
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)

        self._tasks.clear()
        logger.info(f"✅ Worker '{self.worker_name}' stopped")

    async def _worker_loop(self, worker_id: str) -> None:
        """Main worker loop"""
        logger.info(f"👷 Worker {worker_id} started")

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
                logger.info(f"👷 Worker {worker_id} cancelled")
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(1)  # Backoff on error

    async def _process_single_message(self, worker_id: str) -> None:
        """Process single message"""
        try:
            # Dequeue message
            message = await self.queue.dequeue()
            if not message:
                return

            logger.debug(f"👷 Worker {worker_id} processing message {message.id}")

            start_time = datetime.now()

            try:
                # Run processor
                if asyncio.iscoroutinefunction(self.processor):
                    result = await self.processor(message.data)
                else:
                    result = await asyncio.to_thread(self.processor, message.data)

                # Acknowledge message
                await self.queue.acknowledge(message.id)

                processing_time = (datetime.now() - start_time).total_seconds()
                self._processed_count += 1

                logger.info(
                    f"✅ Worker {worker_id} processed {message.id} in {processing_time:.2f}s"
                )

            except Exception as e:
                # Mark as failed
                error_msg = str(e)
                await self.queue.fail(message.id, error_msg)
                self._failed_count += 1

                logger.error(
                    f"❌ Worker {worker_id} failed to process {message.id}: {error_msg}"
                )

        except Exception as e:
            logger.error(f"Worker {worker_id} error in processing loop: {e}")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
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
