"""Shared adapter ports implemented by the active compositor capabilities."""

from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_ui_vo import CursorConfig
from .taxonomy_base_event import EventPayload
from .taxonomy_common_vo import (
    CallbackVO,
    EventNameVO,
    FilePath,
    FrameBufferVO,
    FrameRate,
    MessageVO,
    Resolution,
    ToggleVO,
    VideoWriterVO,
)


class LoggerPort(ABC):
    """Port implemented by adapters that emit structured log messages."""

    @abstractmethod
    def info(self, msg: MessageVO) -> ToggleVO:
        ...

    @abstractmethod
    def warning(self, msg: MessageVO) -> ToggleVO:
        ...

    @abstractmethod
    def error(self, msg: MessageVO) -> ToggleVO:
        ...

    @abstractmethod
    def debug(self, msg: MessageVO) -> ToggleVO:
        ...


class NotificationPort(ABC):
    """Port implemented by adapters that publish and subscribe to events."""

    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO:
        ...

    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO:
        ...


class VideoPort(ABC):
    """Port implemented by the FFmpeg video adapter."""

    @abstractmethod
    def create_writer(
        self, path: FilePath, fps: FrameRate, size: Resolution
    ) -> VideoWriterVO:
        ...

    @abstractmethod
    def write_frame(self, writer: VideoWriterVO, frame: FrameBufferVO) -> ToggleVO:
        ...

    @abstractmethod
    def close_writer(self, writer: VideoWriterVO) -> ToggleVO:
        ...


class UIRendererPort(ABC):
    """Port implemented by the Pillow UI renderer."""

    cursor_config_type: type[CursorConfig] = CursorConfig

    @abstractmethod
    def render_cursor(self, image: object, pos: object, tool: object) -> object:
        ...

    @abstractmethod
    def render_overlay(self, image: object, overlay: object) -> object:
        ...


class ImageProcessingPort(ABC):
    """Port for image operations consumed by animator and compositor capabilities."""

    @abstractmethod
    def process(self, image: object) -> object:
        ...


class RendererPort(ABC):
    """Port implemented by the Pillow frame renderer."""

    @staticmethod
    @abstractmethod
    def render_frame(world: object, camera: object, viewport: object) -> object:
        ...


__all__ = [
    "LoggerPort",
    "NotificationPort",
    "VideoPort",
    "UIRendererPort",
    "ImageProcessingPort",
    "RendererPort",
]
