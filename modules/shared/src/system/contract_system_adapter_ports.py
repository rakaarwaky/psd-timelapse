from abc import ABC, abstractmethod
# PURPOSE: System-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    AssetIdVO,
    ToggleVO,
    ImageBufferVO,
    CountVO,
    ScalarVO,
)


class CachePort(ABC):
    @abstractmethod
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: CountVO
    ) -> ToggleVO: ...
    @abstractmethod
    def delete(self, key: AssetIdVO) -> ToggleVO: ...


class SystemMonitorPort(ABC):
    @abstractmethod
    def get_cpu_percent(self) -> ScalarVO: ...
    @abstractmethod
    def get_memory_usage(self) -> ScalarVO: ...
    @abstractmethod
    def get_gpu_usage(self) -> ScalarVO: ...
