# PURPOSE: Port definitions for all infrastructure adapters

from typing import List, Optional, Protocol, runtime_checkable

from .taxonomy_common_vo import (
    AssetIdVO,
    BlendMode,
    ByteSize,
    CallbackVO,
    ColorMode,
    Duration,
    EventNameVO,
    FilePath,
    FrameBufferVO,
    FrameNumber,
    FrameRate,
    ImageBufferVO,
    IntegerVO,
    LayerCollectionVO,
    MessageVO,
    OverlayBufferVO,
    Rect2D,
    Resolution,
    ScalarVO,
    ShapeTupleVO,
    ToolType,
    Vector2,
    VideoWriterVO,
    ArrayBufferVO,
)
from .taxonomy_base_event import EventPayload


@runtime_checkable
class ImageLibraryPort(Protocol):
    def create_image(
        self, width: ScalarVO, height: ScalarVO, mode: ColorMode = ColorMode.RGBA
    ) -> ImageBufferVO: ...
    def open_image(self, path: FilePath) -> ImageBufferVO: ...
    def composite(
        self, base: ImageBufferVO, overlay: ImageBufferVO, x: ScalarVO, y: ScalarVO
    ) -> ImageBufferVO: ...
    def resize(
        self, image: ImageBufferVO, width: ScalarVO, height: ScalarVO
    ) -> ImageBufferVO: ...
    def save(self, image: ImageBufferVO, path: FilePath) -> None: ...


@runtime_checkable
class ArrayMathPort(Protocol):
    def zeros(self, shape: ShapeTupleVO, dtype: Optional[ScalarVO] = None) -> ArrayBufferVO: ...
    def array(self, data: ArrayBufferVO, dtype: Optional[ScalarVO] = None) -> ArrayBufferVO: ...
    def concatenate(
        self, arrays: List[ArrayBufferVO], axis: Optional[IntegerVO] = None
    ) -> ArrayBufferVO: ...
    def reshape(self, array: ArrayBufferVO, shape: ShapeTupleVO) -> ArrayBufferVO: ...
    def asarray(self, array: ArrayBufferVO, dtype: Optional[ScalarVO] = None) -> ArrayBufferVO: ...


@runtime_checkable
class PsdReaderPort(Protocol):
    def open(self, path: FilePath) -> ImageBufferVO: ...
    def get_layers(self, psd: ImageBufferVO) -> LayerCollectionVO: ...
    def get_composite(self, psd: ImageBufferVO) -> ImageBufferVO: ...
    def get_dimensions(self, psd: ImageBufferVO) -> Resolution: ...


@runtime_checkable
class VideoPort(Protocol):
    def create_writer(
        self, path: FilePath, fps: FrameRate, size: Resolution
    ) -> VideoWriterVO: ...
    def write_frame(self, writer: VideoWriterVO, frame: FrameBufferVO) -> None: ...
    def close_writer(self, writer: VideoWriterVO) -> None: ...


@runtime_checkable
class GpuRendererPort(Protocol):
    def to_gpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    def to_cpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    def composite_gpu(self, layers: LayerCollectionVO) -> ImageBufferVO: ...


@runtime_checkable
class LoggerPort(Protocol):
    def info(self, msg: MessageVO, **kwargs: object) -> None: ...
    def warning(self, msg: MessageVO, **kwargs: object) -> None: ...
    def error(self, msg: MessageVO, **kwargs: object) -> None: ...
    def debug(self, msg: MessageVO, **kwargs: object) -> None: ...


@runtime_checkable
class NotificationPort(Protocol):
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> None: ...
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> None: ...


@runtime_checkable
class TimePort(Protocol):
    def now(self) -> ScalarVO: ...
    def monotonic(self) -> ScalarVO: ...
    def sleep(self, seconds: Duration) -> None: ...


@runtime_checkable
class FileSystemPort(Protocol):
    def read_bytes(self, path: FilePath) -> ByteSize: ...
    def write_bytes(self, path: FilePath, data: ByteSize) -> None: ...
    def exists(self, path: FilePath) -> bool: ...
    def mkdir(self, path: FilePath, parents: bool = True) -> None: ...


@runtime_checkable
class ExrExportPort(Protocol):
    def export_exr(self, image: ImageBufferVO, path: FilePath) -> None: ...


@runtime_checkable
class SystemMonitorPort(Protocol):
    def get_cpu_percent(self) -> ScalarVO: ...
    def get_memory_usage(self) -> ScalarVO: ...
    def get_gpu_usage(self) -> ScalarVO: ...


@runtime_checkable
class RandomPort(Protocol):
    def random(self) -> ScalarVO: ...
    def randint(self, low: IntegerVO, high: IntegerVO) -> IntegerVO: ...
    def choice(self, seq: LayerCollectionVO) -> ImageBufferVO: ...


@runtime_checkable
class VisualDebugPort(Protocol):
    def draw_rect(
        self, image: ImageBufferVO, rect: Rect2D, color: ImageBufferVO
    ) -> ImageBufferVO: ...
    def draw_text(
        self, image: ImageBufferVO, pos: Vector2, text: MessageVO, color: ImageBufferVO
    ) -> ImageBufferVO: ...


@runtime_checkable
class UIRendererPort(Protocol):
    def render_cursor(
        self, image: ImageBufferVO, pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...
    def render_overlay(self, image: ImageBufferVO, overlay: OverlayBufferVO) -> ImageBufferVO: ...


@runtime_checkable
class CompositorPort(Protocol):
    def composite(self, layers: LayerCollectionVO, size: Resolution) -> ImageBufferVO: ...


@runtime_checkable
class LayerCompositorPort(Protocol):
    def composite_layer(
        self,
        base: ImageBufferVO,
        layer: ImageBufferVO,
        blend_mode: BlendMode,
        opacity: ScalarVO,
    ) -> ImageBufferVO: ...


@runtime_checkable
class CursorOverlayPort(Protocol):
    def render_cursor_overlay(
        self, image: ImageBufferVO, cursor_pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...


@runtime_checkable
class ImageProcessingPort(Protocol):
    def process(self, image: ImageBufferVO, **kwargs: object) -> ImageBufferVO: ...


@runtime_checkable
class RendererPort(Protocol):
    def render_frame(self, frame: FrameBufferVO) -> ImageBufferVO: ...


@runtime_checkable
class CachePort(Protocol):
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: Optional[IntegerVO] = None
    ) -> None: ...
    def delete(self, key: AssetIdVO) -> None: ...


@runtime_checkable
class AssetProviderPort(Protocol):
    def get_asset(self, asset_id: AssetIdVO) -> ImageBufferVO: ...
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
