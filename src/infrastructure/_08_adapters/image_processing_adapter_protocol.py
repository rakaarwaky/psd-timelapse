"""
Module: image_processing_adapter_protocol.py

Tujuan:
    Defines the contract for external image manipulation libraries (Pillow, OpenCV).

Masalah:
    Hardcoding Pillow or OpenCV directly into Compositor logic prevents swapping backends.

Solusi:
    Implement ImageProcessingAdapterProtocol.
"""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ImageProcessingAdapterProtocol(Protocol):
    """Protocol for generic image processing operations."""

    def load_image(self, path: str) -> Any: ...
    def save_image(self, image: Any, path: str) -> None: ...
    def composite_alpha(
        self, base: Any, overlay: Any, position: tuple[int, int]
    ) -> Any: ...
