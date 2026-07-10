"""
Module: shared.rendering

Purpose:
    Shared types for the rendering feature (events, errors, config, protocols).
"""

from .taxonomy_rendering_event import (
    EncodingStartedEvent,
    EncodingProgressEvent,
    EncodingCompletedEvent,
    EncodingFailedEvent,
)
from .taxonomy_rendering_error import (
    RenderErrorCategory,
    EncodingFailedError,
    FFmpegNotFoundError,
    InvalidCodecError,
    OutputWriteFailedError,
    ResourceExhaustedError,
)
from .taxonomy_rendering_config_vo import (
    VideoCodec,
    PixelFormat,
    QualityPreset,
    VideoOutputConfig,
)
from .contract_rendering_protocol import *
from .contract_renderer_port import *
from .contract_media_adapter_port import *
from .contract_rendering_adapter_ports import *
from .contract_deterministic_bound_protocol import *

__all__ = [
    # Events
    "EncodingStartedEvent",
    "EncodingProgressEvent",
    "EncodingCompletedEvent",
    "EncodingFailedEvent",
    # Errors
    "RenderErrorCategory",
    "EncodingFailedError",
    "FFmpegNotFoundError",
    "InvalidCodecError",
    "OutputWriteFailedError",
    "ResourceExhaustedError",
    # Config VOs
    "VideoCodec",
    "PixelFormat",
    "QualityPreset",
    "VideoOutputConfig",
]
