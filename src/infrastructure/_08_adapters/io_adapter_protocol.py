"""
Module: io_adapter_protocol.py

Tujuan:
    Defines the contract for File I/O operations from external systems.

Masalah:
    Directors shouldn't know if files are on local disk, S3, or memory.

Solusi:
    Implement IOAdapterProtocol.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class IOAdapterProtocol(Protocol):
    """Protocol for reading and writing payload data."""

    def read_bytes(self, path: str) -> bytes: ...
    def write_bytes(self, path: str, data: bytes) -> None: ...
    def path_exists(self, path: str) -> bool: ...
