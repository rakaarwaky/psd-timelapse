"""
Module: Pattern_Timeout.py

Tujuan:
    Implementasi pola timeout untuk operasi asinkron.

Masalah:
    Operasi eksternal (API, DB, I/O) bisa menggantung selamanya jika terjadi hambatan pada network atau server tujuan.

Solusi:
    Menyediakan decorator dan context manager 'timeout' yang memicu asyncio.TimeoutError jika durasi eksekusi melebihi batas.
"""

import asyncio
from functools import wraps
from typing import Any, Callable


class TimeoutError(Exception):
    """Exception raised when operation times out."""

    pass


def timeout(seconds: int = 5):
    """Decorator to add timeout to async functions."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                raise TimeoutError(f"Operation timed out after {seconds} seconds")

        return wrapper

    return decorator
