"""
Module: _03_locks/__init__.py

Tujuan:
    Entry point untuk sub-modul distributed locking.

Masalah:
    Inisialisasi manager kunci terdistribusi.

Solusi:
    Eksport DistributedLock dan LockManager.
"""

from .Lock_Distributed import DistributedLock, LockManager

__all__ = [
    "DistributedLock",
    "LockManager",
]
