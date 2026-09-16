"""Frame rasterizer capability for SceneFrame to raw pixel conversion."""

from collections.abc import Callable

from PIL import Image

from modules.renderer.src.utility_software_rasterizer import render_scene_software
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.contract_frame_rasterizer_protocol import (
    FrameRasterizerProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import FrameBufferBytesVO


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesFrameRasterizer(FrameRasterizerProtocol):
    """Rasterize composed scene frames through an injected backend function."""

    def __init__(
        self,
        render_fn: Callable[[SceneFrame], Image.Image] | None = None,
        release_fn: Callable[[], None] | None = None,
    ) -> None:
        self._render_fn = render_fn or render_scene_software
        self._release_fn = release_fn or (lambda: None)
        target = getattr(self._render_fn, "func", self._render_fn)
        self._render_name = getattr(target, "__name__", repr(target))

    # ─── Block 2: Protocol ABC Method Implementation ──────────
    def rasterize(self, scene_frame: SceneFrame) -> FrameBufferBytesVO:
        """Draw every visible plane and read back raw RGBA pixels."""
        image = self._render_fn(scene_frame)
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        return FrameBufferBytesVO(
            data=image.tobytes(),
            width=image.width,
            height=image.height,
            frame_index=scene_frame.frame_index,
        )

    def release(self) -> None:
        """Release per-session raster resources deterministically."""
        self._release_fn()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return f"CapabilitiesFrameRasterizer(render_fn={self._render_name})"


__all__ = ["CapabilitiesFrameRasterizer"]
