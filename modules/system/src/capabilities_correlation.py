"""
Module: correlation.py

Tujuan:
    Pengelolaan Correlation ID untuk pelacakan alur eksekusi (request tracing).

Masalah:
    Kehilangan konteks request saat berpindah antar fungsi async atau thread.

Solusi:
    Menggunakan contextvars untuk menyimpan dan meneruskan Correlation ID dalam konteks asynchronous.
"""
import contextvars
from typing import Optional

# ContextVar untuk menyimpan correlation ID dalam konteks async
_correlation_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    'correlation_id', default=None
)

def set_correlation_id(correlation_id: str) -> None:
    """
    Set correlation ID for current context.
    
    Args:
        correlation_id: Unique identifier for request/trace
    """
    _correlation_id.set(correlation_id)

def get_correlation_id() -> Optional[str]:
    """
    Get correlation ID from current context.
    
    Returns:
        Correlation ID if set, None otherwise
    """
    return _correlation_id.get()
