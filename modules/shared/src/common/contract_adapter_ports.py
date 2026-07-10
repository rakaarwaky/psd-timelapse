from abc import ABC, abstractmethod
# PURPOSE: Cross-cutting infrastructure adapter ports (used by 3+ features)



from .taxonomy_common_vo import (
    AssetIdVO,
    BooleanVO,
    ByteSize,
    CallbackVO,
    Duration,
    EventNameVO,
    FilePath,
    FrameBufferVO,
    FrameRate,
    ImageBufferVO,
    IntegerVO,
    LayerCollectionVO,
    MessageVO,
    Resolution,
    ScalarVO,
    VideoWriterVO,
    ArrayBufferVO,
)
from .taxonomy_base_event import EventPayload


class PsdReaderPort(ABC):
    def open(self, path: FilePath) -> ImageBufferVO: ...
    def get_layers(self, psd: ImageBufferVO) -> LayerCollectionVO: ...
    def get_composite(self, psd: ImageBufferVO) -> ImageBufferVO: ...
    def get_dimensions(self, psd: ImageBufferVO) -> Resolution: ...


class VideoPort(ABC):
    def create_writer(
        self, path: FilePath, fps: FrameRate, size: Resolution
    ) -> VideoWriterVO: ...
    def write_frame(self, writer: VideoWriterVO, frame: FrameBufferVO) -> BooleanVO: ...
    def close_writer(self, writer: VideoWriterVO) -> BooleanVO: ...


class LoggerPort(ABC):
    def info(self, msg: MessageVO) -> BooleanVO: ...
    def warning(self, msg: MessageVO) -> BooleanVO: ...
    def error(self, msg: MessageVO) -> BooleanVO: ...
    def debug(self, msg: MessageVO) -> BooleanVO: ...


class NotificationPort(ABC):
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> BooleanVO: ...
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> BooleanVO: ...


class TimePort(ABC):
    def now(self) -> ScalarVO: ...
    def monotonic(self) -> ScalarVO: ...
    def sleep(self, seconds: Duration) -> BooleanVO: ...


class FileSystemPort(ABC):
    def read_bytes(self, path: FilePath) -> ByteSize: ...
    def write_bytes(self, path: FilePath, data: ByteSize) -> BooleanVO: ...
    def exists(self, path: FilePath) -> BooleanVO: ...
    def mkdir(self, path: FilePath, parents: BooleanVO) -> BooleanVO: ...


class RandomPort(ABC):
    def random(self) -> ScalarVO: ...
    def randint(self, low: IntegerVO, high: IntegerVO) -> IntegerVO: ...
    def choice(self, seq: LayerCollectionVO) -> ImageBufferVO: ...


class AssetProviderPort(ABC):
    def get_asset(self, asset_id: AssetIdVO) -> ImageBufferVO: ...
    def list_assets(self) -> LayerCollectionVO: ...


__all__ = [
    "PsdReaderPort",
    "VideoPort",
    "LoggerPort",
    "NotificationPort",
    "TimePort",
    "FileSystemPort",
    "RandomPort",
    "AssetProviderPort",
]
