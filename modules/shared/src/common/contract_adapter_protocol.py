"""Shared adapter protocols implemented by compositor and system capabilities."""

from abc import ABC, abstractmethod

from .taxonomy_base_event import EventPayload
from .taxonomy_common_vo import (
    CallbackVO,
    EventNameVO,
    MessageVO,
    ToggleVO,
)


class LoggerProtocol(ABC):
    """Protocol implemented by adapters that emit structured log messages."""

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


class NotificationProtocol(ABC):
    """Protocol implemented by adapters that publish and subscribe to events."""

    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO:
        ...

    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO:
        ...


class UIRendererProtocol(ABC):
    """Protocol implemented by the Pillow UI renderer."""

    cursor_config_type: type[object] = object

    @abstractmethod
    def render_cursor(self, image: object, pos: object, tool: object) -> object:
        ...

    @abstractmethod
    def render_overlay(self, image: object, overlay: object) -> object:
        ...


class ImageProcessingProtocol(ABC):
    """Protocol for image operations consumed by animator and compositor capabilities."""

    @abstractmethod
    def process(self, image: object) -> object:
        ...


class RendererProtocol(ABC):
    """Protocol implemented by the Pillow frame renderer."""

    @staticmethod
    @abstractmethod
    def render_frame(world: object, camera: object, viewport: object) -> object:
        ...


__all__ = [
    "ImageProcessingProtocol",
    "LoggerProtocol",
    "NotificationProtocol",
    "RendererProtocol",
    "UIRendererProtocol",
]
