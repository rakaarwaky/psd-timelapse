"""
Module: image_processor_protocol.py

Protocol for image processing.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/image_processor_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/image_processor_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `ImageProcessorProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/image_processor_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class ImageProcessorProtocol(Protocol):
    """What the image processor looks like to this module."""

    def apply_mask(self, image: Any, mask: Any) -> Any: ...

    def create_empty_image(
        self,
        width: int,
        height: int,
        color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0),
        mode: str = "RGBA",
    ) -> Any: ...

    def paste_image(
        self,
        target: Any,
        source: Any,
        position: tuple[int, int],
        use_alpha: bool = True,
    ) -> Any: ...

    def draw_rectangle(
        self,
        image: Any,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> Any: ...

    def draw_ellipse(
        self, image: Any, bbox: tuple[float, float, float, float], fill: tuple[int, ...]
    ) -> Any: ...

    def draw_ellipse_outline(
        self,
        image: Any,
        bbox: tuple[float, float, float, float],
        color: tuple[int, ...],
        width: int = 1,
    ) -> Any: ...

    def composite(self, background: Any, foreground: Any) -> Any: ...

    def get_size(self, image: Any) -> tuple[int, int]: ...

    def copy_image(self, image: Any) -> Any: ...
