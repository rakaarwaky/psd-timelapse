# PURPOSE: Port definitions for all infrastructure adapters

from abc import ABC, abstractmethod

from .taxonomy_common_vo import (
    AssetIdVO,
    BlendMode,
    ToggleVO,
    ByteSize,
    CallbackVO,
    ColorMode,
    Duration,
    EventNameVO,
    FilePath,
    FrameBufferVO,
    FrameRate,
    ImageBufferVO,
    CountVO,
    LayerCollectionVO,
    MessageVO,
    OverlayBufferVO,
    Rect2D,
    Resolution,
    ScalarVO,
    ShapeTupleVO,
    Vector2,
    VideoWriterVO,
    ArrayBufferVO,
)
from .taxonomy_base_vo import ToolType
from .taxonomy_base_event import EventPayload



class ImageLibraryPort(ABC):
    @abstractmethod
    def create_image(
        self, width: ScalarVO, height: ScalarVO, mode: ColorMode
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


class PsdReaderPort(ABC):
    @abstractmethod
    def open(self, path: FilePath) -> ImageBufferVO: ...
    @abstractmethod
    def get_layers(self, psd: ImageBufferVO) -> LayerCollectionVO: ...
    @abstractmethod
    def get_composite(self, psd: ImageBufferVO) -> ImageBufferVO: ...
    @abstractmethod
    def get_dimensions(self, psd: ImageBufferVO) -> Resolution: ...


class VideoPort(ABC):
    @abstractmethod
    def create_writer(
        self, path: FilePath, fps: FrameRate, size: Resolution
    ) -> VideoWriterVO: ...
    @abstractmethod
    def write_frame(self, writer: VideoWriterVO, frame: FrameBufferVO) -> ToggleVO: ...
    @abstractmethod
    def close_writer(self, writer: VideoWriterVO) -> ToggleVO: ...


class GpuRendererPort(ABC):
    @abstractmethod
    def to_gpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def to_cpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def composite_gpu(self, layers: LayerCollectionVO) -> ImageBufferVO: ...


class LoggerPort(ABC):
    @abstractmethod
    def info(self, msg: MessageVO) -> ToggleVO: ...
    @abstractmethod
    def warning(self, msg: MessageVO) -> ToggleVO: ...
    @abstractmethod
    def error(self, msg: MessageVO) -> ToggleVO: ...
    @abstractmethod
    def debug(self, msg: MessageVO) -> ToggleVO: ...


class NotificationPort(ABC):
    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO: ...
    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO: ...


class TimePort(ABC):
    @abstractmethod
    def now(self) -> ScalarVO: ...
    @abstractmethod
    def monotonic(self) -> ScalarVO: ...
    @abstractmethod
    def sleep(self, seconds: Duration) -> ToggleVO: ...


class FileSystemPort(ABC):
    @abstractmethod
    def read_bytes(self, path: FilePath) -> ByteSize: ...
    @abstractmethod
    def write_bytes(self, path: FilePath, data: ByteSize) -> ToggleVO: ...
    @abstractmethod
    def exists(self, path: FilePath) -> ToggleVO: ...
    @abstractmethod
    def mkdir(self, path: FilePath, parents: ToggleVO) -> ToggleVO: ...


class ExrExportPort(ABC):
    @abstractmethod
    def export_exr(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class SystemMonitorPort(ABC):
    @abstractmethod
    def get_cpu_percent(self) -> ScalarVO: ...
    @abstractmethod
    def get_memory_usage(self) -> ScalarVO: ...
    @abstractmethod
    def get_gpu_usage(self) -> ScalarVO: ...


class RandomPort(ABC):
    @abstractmethod
    def random(self) -> ScalarVO: ...
    @abstractmethod
    def randint(self, low: CountVO, high: CountVO) -> CountVO: ...
    @abstractmethod
    def choice(self, seq: LayerCollectionVO) -> ImageBufferVO: ...


class VisualDebugPort(ABC):
    @abstractmethod
    def draw_rect(
        self, image: ImageBufferVO, rect: Rect2D, color: ImageBufferVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def draw_text(
        self, image: ImageBufferVO, pos: Vector2, text: MessageVO, color: ImageBufferVO
    ) -> ImageBufferVO: ...


class UIRendererPort(ABC):
    @abstractmethod
    def render_cursor(
        self, image: ImageBufferVO, pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...
    @abstractmethod
    def render_overlay(self, image: ImageBufferVO, overlay: OverlayBufferVO) -> ImageBufferVO: ...


class CompositorPort(ABC):
    @abstractmethod
    def composite(self, layers: LayerCollectionVO, size: Resolution) -> ImageBufferVO: ...


class LayerCompositorPort(ABC):
    @abstractmethod
    def composite_layer(
        self,
        base: ImageBufferVO,
        layer: ImageBufferVO,
        blend_mode: BlendMode,
        opacity: ScalarVO,
    ) -> ImageBufferVO: ...


class CursorOverlayPort(ABC):
    @abstractmethod
    def render_cursor_overlay(
        self, image: ImageBufferVO, cursor_pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...


class ImageProcessingPort(ABC):
    @abstractmethod
    def process(self, image: ImageBufferVO) -> ImageBufferVO: ...


class RendererPort(ABC):
    @abstractmethod
    def render_frame(self, frame: FrameBufferVO) -> ImageBufferVO: ...


class CachePort(ABC):
    @abstractmethod
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: CountVO
    ) -> ToggleVO: ...
    @abstractmethod
    def delete(self, key: AssetIdVO) -> ToggleVO: ...


class AssetProviderPort(ABC):
    @abstractmethod
    def get_asset(self, asset_id: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def list_assets(self) -> LayerCollectionVO: ...


__all__ = [
    "ImageLibraryPort",
    "ArrayMathPort",
    "PsdReaderPort",
    "VideoPort",
    "GpuRendererPort",
    "LoggerPort",
    "NotificationPort",
    "TimePort",
    "FileSystemPort",
    "ExrExportPort",
    "SystemMonitorPort",
    "RandomPort",
    "VisualDebugPort",
    "UIRendererPort",
    "CompositorPort",
    "LayerCompositorPort",
    "CursorOverlayPort",
    "ImageProcessingPort",
    "RendererPort",
    "CachePort",
    "AssetProviderPort",
]
