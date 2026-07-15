"""System module — AES-compliant exports."""

from .infrastructure_queue import DistributedLock, LockManager

__all__ = [
    "DistributedLock",
    "LockManager",
]
