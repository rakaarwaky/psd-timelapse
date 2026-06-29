"""System module — AES-compliant exports."""

from .infrastructure_distributed_lock import DistributedLock, LockManager

__all__ = [
    "DistributedLock",
    "LockManager",
]
