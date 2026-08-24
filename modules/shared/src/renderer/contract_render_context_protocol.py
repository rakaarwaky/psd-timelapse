"""Render context protocol for compute context and shader lifecycle."""

from abc import ABC, abstractmethod

from modules.shared.src.renderer.taxonomy_renderer_vo import (
    RenderBackendKind,
    RenderDeviceConfigVO,
    RenderSessionVO,
)


class RenderContextProtocol(ABC):
    """Contract for initializing and releasing the graphics compute context."""

    @abstractmethod
    def probe_backend(self) -> RenderBackendKind:
        """Report the compute backend this environment resolves to."""

    @abstractmethod
    def acquire_session(self, config: RenderDeviceConfigVO) -> RenderSessionVO:
        """Bind one compute session for the requested output configuration."""

    @abstractmethod
    def release_session(self) -> None:
        """Release the active compute session and its GL resources."""


__all__ = ["RenderContextProtocol"]
