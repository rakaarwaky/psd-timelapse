# PURPOSE: Adapter protocol for IO operations (read/write/exists)

from typing import Protocol, runtime_checkable


@runtime_checkable
class IOAdapterProtocol(Protocol):
    """Protocol for reading and writing payload data."""

    def read_bytes(self, path: str) -> bytes: ...
    def write_bytes(self, path: str, data: bytes) -> None: ...
    def path_exists(self, path: str) -> bool: ...
