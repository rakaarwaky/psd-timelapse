"""
Module: assemble_render_frame.py

Tujuan:
    Menstandarkan data frame sebelum encode/composite.

Masalah:
    Payload frame masih campuran antar service rendering
    tanpa satu tipe canonical.

Solusi:
    RenderFrameAssembler memakai RenderFrame taxonomy sebagai
    tipe output canonical untuk frame production.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    RenderFrame,
)

from typing import Any


def assemble_render_frame(
    frame_number: int,
    layer_id: str,
    image: Any = None,
    frame_type: str = "active",
) -> RenderFrame:
    """
    Buat RenderFrame taxonomy dari komponen mentah.
    """
    return RenderFrame(
        frame_number=frame_number,
        layer_id=layer_id,
        image=image,
        frame_type=frame_type,
    )


def create_blank_frame(frame_number: int, layer_id: str) -> RenderFrame:
    """Buat frame kosong (blank) untuk gap di timeline."""
    return RenderFrame(
        frame_number=frame_number,
        layer_id=layer_id,
        frame_type="blank",
    )


def create_hold_frame(frame_number: int, layer_id: str) -> RenderFrame:
    """Buat frame hold (freeze dari frame sebelumnya)."""
    return RenderFrame(
        frame_number=frame_number,
        layer_id=layer_id,
        frame_type="hold",
    )


__all__ = ["assemble_render_frame", "create_blank_frame", "create_hold_frame"]
