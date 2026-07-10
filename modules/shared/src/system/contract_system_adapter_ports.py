from abc import ABC, abstractmethod
# PURPOSE: System-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    AssetIdVO,
    BooleanVO,
    ImageBufferVO,
    IntegerVO,
    ScalarVO,
)


class CachePort(ABC):
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: IntegerVO
    ) -> BooleanVO: ...
    def delete(self, key: AssetIdVO) -> BooleanVO: ...


class SystemMonitorPort(ABC):
    def get_cpu_percent(self) -> ScalarVO: ...
    def get_memory_usage(self) -> ScalarVO: ...
    def get_gpu_usage(self) -> ScalarVO: ...
