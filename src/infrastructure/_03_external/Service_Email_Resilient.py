"""
Module: Service_Email_Resilient.py

Tujuan:
    Menambahkan aspek resiliensi (rate limiting) pada pengiriman email.

Masalah:
    Aplikasi bisa mengirim terlalu banyak email dalam waktu singkat, menyebabkan pemblokiran oleh provider (throttling).

Solusi:
    RateLimitedEmailAdapter menerapkan algoritma Token Bucket dan antrian latar belakang untuk mengontrol laju pengiriman email.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections import deque
from typing import Deque, Set

from .protocols import IEmailPort

logger = logging.getLogger(__name__)


class RateLimitedEmailAdapter(IEmailPort):
    """Email adapter with Token Bucket rate limiting."""

    def __init__(
        self,
        email_adapter: IEmailPort,
        rate_limit: int = 10,  # emails per second
    ):
        self.email_adapter = email_adapter
        self.rate_limit = rate_limit
        self.tokens = float(rate_limit)
        self.last_update = time.time()
        self.queue: Deque = deque()
        self.lock = asyncio.Lock()
        self._running = True
        self._worker_tasks: Set[asyncio.Task] = set()
        self._queue_task: asyncio.Task | None = None

        # Start background task to process queue
        self._queue_task = asyncio.create_task(self._process_queue())

    async def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send email with rate limiting."""
        async with self.lock:
            if not await self._acquire_token():
                # Queue the email if rate limit exceeded
                logger.debug("Rate limit exceeded, queuing email...")
                future = asyncio.Future()
                self.queue.append((to, subject, body, future))
                return await future

        return await self._send_email_internal(to, subject, body)

    async def _acquire_token(self) -> bool:
        """Acquire token for rate limiting (Token Bucket)."""
        now = time.time()
        time_passed = now - self.last_update
        self.last_update = now

        # Add tokens based on time passed
        self.tokens = min(
            float(self.rate_limit), self.tokens + time_passed * self.rate_limit
        )

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

    async def _process_queue(self):
        """Process queued emails."""
        while self._running:
            try:
                if self.queue:
                    async with self.lock:
                        if await self._acquire_token():
                            to, subject, body, future = self.queue.popleft()
                            task = asyncio.create_task(
                                self._process_email(to, subject, body, future)
                            )
                            self._worker_tasks.add(task)
                            task.add_done_callback(self._worker_tasks.discard)
                await asyncio.sleep(0.1)  # Check every 100ms
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error processing email queue: {e}")

    async def _process_email(
        self, to: str, subject: str, body: str, future: asyncio.Future
    ):
        """Process individual email from queue."""
        try:
            result = await self._send_email_internal(to, subject, body)
            future.set_result(result)
        except Exception as e:
            future.set_exception(e)

    async def _send_email_internal(self, to: str, subject: str, body: str) -> bool:
        """Internal method to send email."""
        return await self.email_adapter.send_email(to, subject, body)

    async def shutdown(self) -> None:
        """Stop queue processing and cleanup background async tasks."""
        self._running = False
        while self.queue:
            _, _, _, future = self.queue.popleft()
            if not future.done():
                future.cancel()

        if self._queue_task is not None and not self._queue_task.done():
            self._queue_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._queue_task

        pending_workers = [task for task in self._worker_tasks if not task.done()]
        for task in pending_workers:
            task.cancel()
        if pending_workers:
            await asyncio.gather(*pending_workers, return_exceptions=True)
