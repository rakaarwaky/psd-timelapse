from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import FilePath, ByteSize
# PURPOSE: Adapter protocol for IO operations (read/write/exists)




class IOAdapterProtocol(ABC):
    """Protocol for reading and writing payload data."""

    @abstractmethod
    def read_bytes(self, path: FilePath) -> ByteSize: ...
    @abstractmethod
    def write_bytes(self, path: FilePath, data: ByteSize) -> None: ...
    @abstractmethod
    def path_exists(self, path: FilePath) -> BooleanVO: ...
