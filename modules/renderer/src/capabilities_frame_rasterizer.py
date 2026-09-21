"""Frame rasterizer capability for SceneFrame to raw pixel conversion."""

from collections.abc import Callable, Sequence

from PIL import Image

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
        render_fn: Callable[[SceneFrame], Image.Image],
        release_fn: Callable[[], None] | None = None,
        render_batch_fn: Callable[[Sequence[SceneFrame]], list[Image.Image]]
        | None = None,
    ) -> None:
        self._render_fn = render_fn
        self._release_fn = release_fn or (lambda: None)
        self._render_batch_fn = render_batch_fn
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

    def rasterize_batch(
        self,
        scene_frames: Sequence[SceneFrame],
    ) -> list[FrameBufferBytesVO]:
        """Rasterize a shutter group, using the batched GPU path when available.

        When ``render_batch_fn`` was injected at construction (the GPU
        ``render_batch`` helper), all sub-samples are drawn in one GL context
        with PBO double-buffer readback, reducing per-frame overhead versus
        N sequential ``rasterize`` calls. Without it, falls back to
        sequential calls.
        """
        if self._render_batch_fn is not None:
            images = self._render_batch_fn(scene_frames)
        else:
            images = [self._render_fn(sf) for sf in scene_frames]
        return [
            FrameBufferBytesVO(
                data=(
                    _img.convert("RGBA").tobytes()
                    if _img.mode != "RGBA"
                    else _img.tobytes()
                ),
                width=_img.width,
                height=_img.height,
                frame_index=sf.frame_index,
            )
            for _img, sf in zip(images, scene_frames)
        ]

    def release(self) -> None:
        """Release per-session raster resources deterministically."""
        self._release_fn()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return f"CapabilitiesFrameRasterizer(render_fn={self._render_name})"


__all__ = ["CapabilitiesFrameRasterizer"]
