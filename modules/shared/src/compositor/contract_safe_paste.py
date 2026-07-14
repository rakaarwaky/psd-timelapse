"""
Module: contract_safe_paste.py

Tujuan:
    Contract (port) + canonical implementation for safe image pasting used by
    composition capabilities.

Masalah:
    Capability files need SafePasteWorker but must not import it from a peer
    capability module (AES201). The interface AND its canonical impl live here
    in the contract layer.

Solusi:
    Declare SafePasteProtocol (the abstraction) and SafePasteWorker (the
    canonical implementation). Capabilities depend on the protocol; instantiation
    sites use the contract-layer impl. No capability->capability, no cycle.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class SafePasteProtocol(ABC):
    """Abstraction for clipped, alpha-aware image pasting."""

    @staticmethod
    @abstractmethod
    def safe_paste(
        dest: Any, source: Any, pos: tuple[int, int], image_processor: Any
    ) -> Any:
        ...


class SafePasteWorker(SafePasteProtocol):
    """Worker utility that calculates intersections and crops before pasting."""

    @staticmethod
    def safe_paste(dest: Any, source: Any, pos: tuple[int, int], image_processor: Any) -> Any:
        """Safely paste source onto dest with manual clipping."""
        dest_w, dest_h = image_processor.get_size(dest)
        src_w, src_h = image_processor.get_size(source)
        x, y = pos

        inter_x1 = max(0, x)
        inter_y1 = max(0, y)
        inter_x2 = min(dest_w, x + src_w)
        inter_y2 = min(dest_h, y + src_h)

        if inter_x1 >= inter_x2 or inter_y1 >= inter_y2:
            return dest

        crop_x = inter_x1 - x
        crop_y = inter_y1 - y
        crop_w = inter_x2 - inter_x1
        crop_h = inter_y2 - inter_y1

        source_crop = image_processor.crop(
            source, (crop_x, crop_y, crop_x + crop_w, crop_y + crop_h)
        )

        try:
            return image_processor.paste_image(
                dest, source_crop, (inter_x1, inter_y1), use_alpha=True
            )
        except Exception:
            return dest


__all__ = ["SafePasteProtocol", "SafePasteWorker"]
