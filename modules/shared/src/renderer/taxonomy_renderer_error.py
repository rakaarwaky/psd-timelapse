"""Domain error types for the PSD Timelapse Renderer module."""

from __future__ import annotations


class RendererError(Exception):
    """Base exception for all Renderer domain errors."""


class GpuInitializationError(RendererError, RuntimeError):
    """Raised when EGL display, context, or GPU pipeline initialization fails."""


class GpuContextBindError(RendererError, RuntimeError):
    """Raised when binding or releasing EGL context to a thread fails."""


class RasterizationError(RendererError, RuntimeError):
    """Raised when software or GPU frame rasterization fails."""


class VideoEncodingError(RendererError, RuntimeError):
    """Raised when FFmpeg video encoding, frame piping, or muxing fails."""


class CodecSelectionError(RendererError, ValueError):
    """Raised when an unsupported or unavailable video codec is selected."""


class SurfaceManagementError(RendererError, KeyError):
    """Raised when surface texture caching, retrieval, or eviction fails."""


__all__ = [
    "CodecSelectionError",
    "GpuContextBindError",
    "GpuInitializationError",
    "RasterizationError",
    "RendererError",
    "SurfaceManagementError",
    "VideoEncodingError",
]
