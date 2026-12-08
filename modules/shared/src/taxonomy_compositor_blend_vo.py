"""Stateless Photoshop blend-mode math shared by both raster backends.

``blend_nonnormal`` is the single source of truth for the four non-normal
blend modes (multiply, screen, overlay, color_burn). The CPU software
rasterizer (``modules.shared.src.utility_software_rasterizer``) and the GPU
rasterizer's CPU-composite fallback
(``modules.renderer.src.utility_gpu_rasterizer``) both call this so their
per-channel results stay numerically identical.

The home is taxonomy, not utility, for the same AES201 reason as the other
stateless GL helpers in ``taxonomy_renderer_gl_vo`` /
``taxonomy_renderer_fbo_vo``: a utility may not import a sibling utility, so a
shared stateless helper both backends call has no legal utility home. The
formula body (PIL/numpy per-channel math) lives here; the GPU/GL state
machinery (``glBlendFunc`` factors, FBO readback, texture re-upload) stays in
the renderer utility.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageChops


class CompositorBlendHelper:
    """Namespace class for the shared non-normal blend-mode math."""

    @staticmethod
    def blend_nonnormal(
        base_img: Image.Image, overlay_img: Image.Image, mode: str
    ) -> Image.Image:
        """Blend *overlay_img* over *base_img* with a non-normal Photoshop mode.

        Both images must be RGBA and the same size. "multiply" and "screen"
        use PIL.ImageChops semantics (per-channel multiply / 1-(1-a)(1-b));
        "overlay" and "color_burn" use the standard Photoshop per-channel
        formulas. The result is the source-over composite of the blended RGB
        over the base: ``out_rgb = base_rgb*(1-src_a) + blended*src_a`` so
        the caller can paste it directly. Alpha is
        ``base_a + src_a*(1-base_a)``.

        An unrecognized *mode* is treated as ``color_burn``: the four blend
        keys the compositor emits are exactly these, and ``color_burn`` is
        the fallback branch (the ``else``) of the hand-rolled formula path.
        """
        if mode in ("multiply", "screen"):
            blended = (
                ImageChops.multiply(base_img, overlay_img)
                if mode == "multiply"
                else ImageChops.screen(base_img, overlay_img)
            )
            return blended
        base_arr = np.asarray(base_img, dtype=np.float32) / 255.0
        ovl_arr = np.asarray(overlay_img, dtype=np.float32) / 255.0
        src_a = ovl_arr[..., 3:4]
        if mode == "overlay":
            base_rgb = base_arr[..., :3]
            ovl_rgb = ovl_arr[..., :3]
            blended = np.where(
                base_rgb < 0.5,
                2.0 * base_rgb * ovl_rgb,
                1.0 - 2.0 * (1.0 - base_rgb) * (1.0 - ovl_rgb),
            )
        else:  # color_burn (and any unrecognized mode: fallback branch)
            base_rgb = base_arr[..., :3]
            ovl_rgb = ovl_arr[..., :3]
            eps = 1e-5
            blended = np.clip(base_rgb / (1.0 - ovl_rgb + eps), 0.0, 1.0)
        out_rgb = base_arr[..., :3] * (1.0 - src_a) + blended * src_a
        out_a = base_arr[..., 3:4] + src_a * (1.0 - base_arr[..., 3:4])
        out = np.concatenate([out_rgb, out_a], axis=-1)
        return Image.fromarray((out * 255.0).round().astype(np.uint8), mode="RGBA")


# Module-level alias so existing call sites keep working unchanged.
blend_nonnormal = CompositorBlendHelper.blend_nonnormal

__all__ = [
    "CompositorBlendHelper",
    "blend_nonnormal",
]
