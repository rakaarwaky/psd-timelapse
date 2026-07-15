"""System module — AES-compliant exports."""

from .infrastructure_execution import DistributedLock, LockManager

__all__ = [
    "DistributedLock",
    "LockManager",
]
