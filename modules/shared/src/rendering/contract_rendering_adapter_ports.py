from abc import ABC, abstractmethod
# PURPOSE: Rendering-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    BooleanVO,
    FilePath,
    ImageBufferVO,
    IntegerVO,
    LayerCollectionVO,
    ScalarVO,
    ShapeTupleVO,
    ArrayBufferVO,
)


class ImageLibraryPort(ABC):
    def create_image(
        self, width: ScalarVO, height: ScalarVO, mode: str
    ) -> ImageBufferVO: ...
    def open_image(self, path: FilePath) -> ImageBufferVO: ...
    def composite(
        self, base: ImageBufferVO, overlay: ImageBufferVO, x: ScalarVO, y: ScalarVO
    ) -> ImageBufferVO: ...
    def resize(
        self, image: ImageBufferVO, width: ScalarVO, height: ScalarVO
    ) -> ImageBufferVO: ...
    def save(self, image: ImageBufferVO, path: FilePath) -> BooleanVO: ...


class ArrayMathPort(ABC):
    def zeros(self, shape: ShapeTupleVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    def array(self, data: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    def concatenate(
        self, arrays: LayerCollectionVO, axis: IntegerVO
    ) -> ArrayBufferVO: ...
    def reshape(self, array: ArrayBufferVO, shape: ShapeTupleVO) -> ArrayBufferVO: ...
    def asarray(self, array: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...


class ExrExportPort(ABC):
    def export_exr(self, image: ImageBufferVO, path: FilePath) -> BooleanVO: ...


class GpuRendererPort(ABC):
    def to_gpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    def to_cpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    def composite_gpu(self, layers: LayerCollectionVO) -> ImageBufferVO: ...
