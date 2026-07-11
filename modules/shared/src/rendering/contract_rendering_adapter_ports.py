from abc import ABC, abstractmethod
# PURPOSE: Rendering-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    ToggleVO,
    FilePath,
    ImageBufferVO,
    CountVO,
    LayerCollectionVO,
    ScalarVO,
    ShapeTupleVO,
    ArrayBufferVO,
)


class ImageLibraryPort(ABC):
    @abstractmethod
    def create_image(
        self, width: ScalarVO, height: ScalarVO, mode: str
    ) -> ImageBufferVO: ...
    @abstractmethod
    def open_image(self, path: FilePath) -> ImageBufferVO: ...
    @abstractmethod
    def composite(
        self, base: ImageBufferVO, overlay: ImageBufferVO, x: ScalarVO, y: ScalarVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def resize(
        self, image: ImageBufferVO, width: ScalarVO, height: ScalarVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def save(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class ArrayMathPort(ABC):
    @abstractmethod
    def zeros(self, shape: ShapeTupleVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    @abstractmethod
    def array(self, data: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    @abstractmethod
    def concatenate(
        self, arrays: LayerCollectionVO, axis: CountVO
    ) -> ArrayBufferVO: ...
    @abstractmethod
    def reshape(self, array: ArrayBufferVO, shape: ShapeTupleVO) -> ArrayBufferVO: ...
    @abstractmethod
    def asarray(self, array: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...


class ExrExportPort(ABC):
    @abstractmethod
    def export_exr(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class GpuRendererPort(ABC):
    @abstractmethod
    def to_gpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def to_cpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def composite_gpu(self, layers: LayerCollectionVO) -> ImageBufferVO: ...
