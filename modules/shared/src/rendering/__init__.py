"""
Module: shared.rendering

Tujuan:
    Menyediakan shared types untuk rendering feature (events, errors).

Masalah:
    Rendering types perlu diakses oleh module rendering dan module lain.

Solusi:
    Mendefinisikan shared types dengan naming convention AES di subfolder rendering.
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
from .contract_rendering_protocol import *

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
]
