"""
Module: rate_limit.py

Tujuan:
    Rate limiting middleware untuk FastAPI

Masalah:
    Butuh mencegah API abuse dengan membatasi request rate

Solusi:
    Implementasi token bucket algorithm dengan Redis sebagai backend
"""

from __future__ import annotations

import time
from typing import Callable, Optional
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from src.surfaces._00_api.security import SecurityConfig


class RateLimiter:
    """Rate limiter using token bucket algorithm."""

    def __init__(
        self,
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000,
        redis_client=None,
    ):
        """
        Initialize rate limiter.

        Args:
            requests_per_minute: Maximum requests per minute
            requests_per_hour: Maximum requests per hour
            redis_client: Redis client for distributed rate limiting
        """
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.redis_client = redis_client

        # In-memory storage for development/testing
        self.in_memory_store = {}

    def _get_key(self, identifier: str, window: str) -> str:
        """Get rate limit key.

        Args:
            identifier: Unique identifier (IP or user_id)
            window: Time window (minute, hour)

        Returns:
            Redis key or in-memory key
        """
        return f"rate_limit:{identifier}:{window}"

    def _get_timestamps(self, key: str) -> list:
        """Get request timestamps for a key.

        Args:
            key: Rate limit key

        Returns:
            List of timestamps
        """
        if self.redis_client:
            data = self.redis_client.get(key)
            return eval(data) if data else []
        else:
            return self.in_memory_store.get(key, [])

    def _set_timestamps(self, key: str, timestamps: list) -> None:
        """Set request timestamps for a key.

        Args:
            key: Rate limit key
            timestamps: List of timestamps
        """
        if self.redis_client:
            self.redis_client.setex(key, 3600, str(timestamps))  # Expire in 1 hour
        else:
            self.in_memory_store[key] = timestamps

    def is_allowed(self, identifier: str, window: str = "minute") -> tuple[bool, dict]:
        """
        Check if request is allowed under rate limit.

        Args:
            identifier: Unique identifier (IP or user_id)
            window: Time window (minute, hour)

        Returns:
            Tuple of (is_allowed, rate_limit_info)
        """
        current_time = time.time()
        key = self._get_key(identifier, window)

        # Get existing timestamps
        timestamps = self._get_timestamps(key)

        # Filter timestamps within the window
        window_seconds = 60 if window == "minute" else 3600
        timestamps = [ts for ts in timestamps if current_time - ts < window_seconds]

        # Check limit
        limit = (
            self.requests_per_minute if window == "minute" else self.requests_per_hour
        )
        count = len(timestamps)

        if count >= limit:
            # Calculate retry after
            oldest_timestamp = timestamps[0]
            retry_after = int(oldest_timestamp + window_seconds - current_time)
            return False, {
                "limit": limit,
                "remaining": 0,
                "reset": int(oldest_timestamp + window_seconds),
            }

        # Add current timestamp
        timestamps.append(current_time)
        self._set_timestamps(key, timestamps)

        return True, {
            "limit": limit,
            "remaining": limit - count - 1,
            "reset": int(current_time + window_seconds),
        }


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware for FastAPI."""

    def __init__(
        self,
        app,
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000,
        redis_client=None,
        skip_paths: Optional[list[str]] = None,
    ):
        """
        Initialize rate limit middleware.

        Args:
            app: FastAPI application
            requests_per_minute: Maximum requests per minute
            requests_per_hour: Maximum requests per hour
            redis_client: Redis client for distributed rate limiting
            skip_paths: List of paths to skip rate limiting
        """
        super().__init__(app)
        self.rate_limiter = RateLimiter(
            requests_per_minute=requests_per_minute,
            requests_per_hour=requests_per_hour,
            redis_client=redis_client,
        )
        self.skip_paths = skip_paths or [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/system/health",
            "/api/auth/login",
            "/api/auth/register",
        ]

    async def dispatch(self, request: Request, call_next: Callable):
        """
        Process request with rate limiting.

        Args:
            request: Incoming request
            call_next: Next middleware or route handler

        Returns:
            Response with rate limit headers or error
        """
        # Skip rate limiting for certain paths
        if request.url.path in self.skip_paths:
            response = await call_next(request)
            return response

        # Get identifier (use IP address for now, could use user_id for authenticated users)
        identifier = request.client.host if request.client else "unknown"

        # Check minute rate limit
        allowed, info = self.rate_limiter.is_allowed(identifier, "minute")

        # Add rate limit headers
        headers = {
            "X-RateLimit-Limit": str(info["limit"]),
            "X-RateLimit-Remaining": str(info["remaining"]),
            "X-RateLimit-Reset": str(info["reset"]),
            "X-RateLimit-Window": "minute",
        }

        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": info["reset"] - int(time.time()),
                },
                headers={
                    **headers,
                    "Retry-After": str(info["reset"] - int(time.time())),
                },
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers to response
        for key, value in headers.items():
            response.headers[key] = value

        return response


__all__ = [
    "RateLimiter",
    "RateLimitMiddleware",
]
