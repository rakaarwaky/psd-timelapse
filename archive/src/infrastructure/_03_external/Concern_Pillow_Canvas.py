"""
Module: Concern_Pillow_Canvas.py

Tujuan:
    Manajemen area kerja utama (Canvas) tempat konten PSD ditampilkan.

Masalah:
    Penentuan lokasi dan skala konten gambar di dalam bingkai UI aplikasi agar terlihat proporsional.

Solusi:
    CanvasRenderer yang menghitung rect kanvas dan melakukan scaling konten secara otomatis agar pas di viewport.
"""

from PIL import Image, ImageDraw

from .Concern_Pillow_Base import BaseRenderer
from .pillow_constants_adapter import (
    HEADER_HEIGHT,
    LAYERS_PANEL_HEIGHT,
    LEFT_TOOLBAR_WIDTH,
    RIGHT_TOOLBAR_WIDTH,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    PSColors,
)


class CanvasRenderer(BaseRenderer):
    """Renders the central canvas viewport."""

    def _resolve_canvas_rect(
        self, frame_size: tuple[int, int] | None = None
    ) -> tuple[int, int, int, int]:
        width, height = frame_size or (VIDEO_WIDTH, VIDEO_HEIGHT)
        left = LEFT_TOOLBAR_WIDTH
        top = HEADER_HEIGHT
        right = width - RIGHT_TOOLBAR_WIDTH
        bottom = height - LAYERS_PANEL_HEIGHT
        return left, top, right, bottom

    def draw_background(
        self, draw: ImageDraw.ImageDraw, frame_size: tuple[int, int] | None = None
    ) -> None:
        """Draw Photoshop-like white canvas background."""
        left, top, right, bottom = self._resolve_canvas_rect(frame_size)

        draw.rectangle([left, top, right, bottom], fill=(255, 255, 255))  # type: ignore[arg-type]

    def place_content(self, frame: Image.Image, content: Image.Image) -> None:
        """Center and scale the PSD content within the canvas area."""
        left, top, right, bottom = self._resolve_canvas_rect(frame.size)

        view_w = right - left
        view_h = bottom - top

        cw, ch = content.size
        scale = min(view_w / cw, view_h / ch) * 0.9
        nw, nh = int(cw * scale), int(ch * scale)

        resized = content.resize((nw, nh), Image.Resampling.LANCZOS)

        ix = left + (view_w - nw) // 2
        iy = top + (view_h - nh) // 2

        # Use alpha mask if content is RGBA to preserve gray world background
        if resized.mode == "RGBA":
            frame.paste(resized, (int(ix), int(iy)), resized)
        else:
            frame.paste(resized, (int(ix), int(iy)))
