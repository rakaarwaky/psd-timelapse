"""
Module: Adapter_RateLimitedEmail.py

Tujuan:
    Wrapper rate limiter untuk provider email.

Masalah:
    Sama halnya dengan Email Resilient, diperlukan pembatasan request per detik untuk mematuhi kuota API.

Solusi:
    Adapter ini menggunakan semaphore atau token bucket untuk memastikan throughput email berada dalam batas aman.
"""

import asyncio
import time
from collections import deque
from typing import Deque, Protocol


# In Core/Contracts/Ports ideally
class IEmailPort(Protocol):
    async def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send email to recipient"""
        ...


class RateLimitedEmailAdapter(IEmailPort):
    """Email adapter with rate limiting"""

    def __init__(
        self,
        email_adapter: IEmailPort,
        rate_limit: int = 10,  # emails per second
        burst_limit: int = 20,
    ):
        self.email_adapter = email_adapter
        self.rate_limit = rate_limit
        self.burst_limit = burst_limit
        self.tokens = rate_limit
        self.last_update = time.time()
        self.queue: Deque = deque()
        self.lock = asyncio.Lock()

        # Start background task to process queue
        asyncio.create_task(self._process_queue())

    async def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send email with rate limiting"""
        async with self.lock:
            if not await self._acquire_token():
                # Queue the email if rate limit exceeded
                future = asyncio.Future()
                self.queue.append((to, subject, body, future))
                return await future

        return await self._send_email_internal(to, subject, body)

    async def _acquire_token(self) -> bool:
        """Acquire token for rate limiting"""
        now = time.time()
        time_passed = now - self.last_update
        self.last_update = now

        # Add tokens based on time passed
        self.tokens = min(self.rate_limit, self.tokens + time_passed * self.rate_limit)

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

    async def _process_queue(self):
        """Process queued emails"""
        while True:
            try:
                if self.queue:
                    async with self.lock:
                        if await self._acquire_token():
                            to, subject, body, future = self.queue.popleft()
                            asyncio.create_task(
                                self._process_email(to, subject, body, future)
                            )

                await asyncio.sleep(0.1)  # Check every 100ms
            except Exception as e:
                print(f"Error processing email queue: {e}")

    async def _process_email(
        self, to: str, subject: str, body: str, future: asyncio.Future
    ):
        """Process individual email"""
        try:
            result = await self._send_email_internal(to, subject, body)
            future.set_result(result)
        except Exception as e:
            future.set_exception(e)

    async def _send_email_internal(self, to: str, subject: str, body: str) -> bool:
        """Internal method to send email"""
        return await self.email_adapter.send_email(to, subject, body)

    def get_queue_size(self) -> int:
        """Get current queue size"""
        return len(self.queue)


class SendGridAdapter(IEmailPort):
    """Concrete email adapter for SendGrid"""

    async def send_email(self, to: str, subject: str, body: str) -> bool:
        # Actual SendGrid implementation would go here
        print(f"Sending email to {to}: {subject}")
        await asyncio.sleep(0.1)  # Simulate API call
        return True
