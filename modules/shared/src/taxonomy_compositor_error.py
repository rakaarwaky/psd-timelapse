"""Domain error types for the PSD Timelapse Compositor module."""

from __future__ import annotations


class CompositorError(RuntimeError):
    """Base exception for all Compositor domain errors."""


class RunReservationError(CompositorError, RuntimeError):
    """Raised when a second video asks for the one reservation a run may hold."""


class SceneAssemblyError(CompositorError, RuntimeError):
    """Raised when assembling scene layout, visual layers, or scene graph fails."""


class CameraProjectionError(CompositorError, ValueError):
    """Raised when camera 3D projection, raycasting, or view frustum fails."""


class MockupLayerError(CompositorError, ValueError):
    """Raised when mockup base layers, safe-areas, or displacements fail."""


class PhotoshopUiAssetError(CompositorError, FileNotFoundError):
    """Raised when Photoshop UI chrome icons, canvas frames, or pointers are missing."""


class FrameCompositionError(CompositorError, RuntimeError):
    """Raised when alpha compositing, PIL rendering, or layer blending fails."""


__all__ = [
    "CameraProjectionError",
    "CompositorError",
    "FrameCompositionError",
    "MockupLayerError",
    "PhotoshopUiAssetError",
    "RunReservationError",
    "SceneAssemblyError",
]
