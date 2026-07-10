from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Adapter protocol for IO operations (read/write/exists)




class IOAdapterProtocol(ABC):
    """Protocol for reading and writing payload data."""

    @abstractmethod
    def read_bytes(self, path: str) -> bytes: ...
    @abstractmethod
    def write_bytes(self, path: str, data: bytes) -> None: ...
    @abstractmethod
    def path_exists(self, path: str) -> bool: ...
