from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: System-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    AssetIdVO,
    BooleanVO,
    ImageBufferVO,
    IntegerVO,
    ScalarVO,
)


class CachePort(ABC):
    @abstractmethod
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: IntegerVO
    ) -> BooleanVO: ...
    @abstractmethod
    def delete(self, key: AssetIdVO) -> BooleanVO: ...


class SystemMonitorPort(ABC):
    @abstractmethod
    def get_cpu_percent(self) -> ScalarVO: ...
    @abstractmethod
    def get_memory_usage(self) -> ScalarVO: ...
    @abstractmethod
    def get_gpu_usage(self) -> ScalarVO: ...
