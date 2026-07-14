"""
Module: Adapter_Pillow_Modeler.py

Tujuan:
    Orkestrator utama untuk perakitan seluruh frame UI aplikasi.

Masalah:
    Pemisahan logika render komponen UI (header, toolbar, canvas) membutuhkan satu pengelola pusat agar menghasilkan frame yang utuh.

Solusi:
    AdapterPillowModeler yang menggabungkan output dari berbagai sub-renderer menjadi satu gambar RGB final.
"""

from typing import Any

from PIL import Image, ImageDraw

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
)
from src.infrastructure._03_external.external_protocol import (
    UiRendererPort as UIRendererPort,
)

from .Adapter_Pillow_UI import AdapterPillowUI
from .Concern_Pillow_Base import HAS_PILLOW
from .Concern_Pillow_Canvas import CanvasRenderer
from .Concern_Pillow_Constants import VIDEO_HEIGHT, VIDEO_WIDTH, PSColors
from .Concern_Pillow_Header import HeaderRenderer
from .Concern_Pillow_Toolbars import ToolbarRenderer

"""
Core Orchestrator for UI Rendering.
Combines modular renderers to produce the final frame.
"""


# ── Classification Summary ─────────────────────────────────────────────
# AdapterPillowModeler: 5 Public, 0 Helper, 0 Utility


class AdapterPillowModeler(UIRendererPort, AdapterMixin):
    """
    Main Orchestrator for UI Rendering.
    Facade that uses sub-renderers to build the UI.
    """

    # [Helper]
    def __init__(self) -> None:
        if not HAS_PILLOW:
            raise ImportError("Pillow not installed")

        self.header = HeaderRenderer()
        self.toolbar = ToolbarRenderer()
        self.canvas = CanvasRenderer()
        self.layers = AdapterPillowUI()

    # [Public]
    def render_frame(
        self, canvas_content: Image.Image, layers: list[Any] = None
    ) -> Image.Image:  # type: ignore[assignment]
        """Render the complete UI frame with the given canvas content.

        Args:
            canvas_content: PSD content image to place in canvas area
            layers: Optional list of layer dicts for panel display
        """

        # 1. Create Base Frame
        frame = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), PSColors.DARK)
        draw = ImageDraw.Draw(frame)

        # 2. Draw Canvas Background & Content
        self.canvas.draw_background(draw, frame.size)
        self.canvas.place_content(frame, canvas_content)

        # 3. Draw UI Components
        self.header.draw(draw, frame)
        self.toolbar.draw_left(draw, frame)
        self.toolbar.draw_right(draw, frame)

        # 4. Draw Layer Panel
        if layers is not None:
            self.layers.draw(draw, frame, layers, active_idx=0)

        return frame

    # [Public]
    def render_overlay(
        self,
        base_frame: Image.Image,
        overlay_type: str,
        position: tuple[int, int],
        **options: Any,
    ) -> Image.Image:
        """Render an overlay onto a base frame. MVP implementation."""
        # For now, just return the base frame
        return base_frame

    # [Public]
    def clear_overlays(self) -> None:
        """Clear all active overlays. MVP implementation."""
        pass

    # [Public]
    def render_static_ui(self, layers: list[Any] = None) -> Image.Image:  # type: ignore[assignment]
        """
        Render only the static UI chrome (no canvas content).

        Used for multi-layer compositing optimization.
        Returns RGBA image with transparent canvas area.

        Args:
            layers: Optional list of layer dicts for panel display
        """
        # Create frame with dark background
        frame = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), PSColors.DARK + (255,))
        draw = ImageDraw.Draw(frame)

        # Draw gray canvas area (world background)
        self.canvas.draw_background(draw, frame.size)

        # Draw UI chrome on top
        self.header.draw(draw, frame)
        self.toolbar.draw_left(draw, frame)
        self.toolbar.draw_right(draw, frame)

        # Layer Panel
        if layers is None:
            layers = [  # type: ignore[unreachable]
                {"name": "Layer 1", "visible": True},
                {"name": "Background", "visible": True, "locked": True},
            ]
        self.layers.draw(draw, frame, layers, active_idx=0)

        return frame

    # [Public]
    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Pillow UI Modeler",
            version="1.0.0",
            library_name="Pillow",
            library_version="N/A",
            capabilities=("ui_orchestration", "frame_assembly"),
        )

    # [Public]
    def health_check(self) -> bool:
        """Check if Pillow is available."""
        return HAS_PILLOW
