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

The four blend keys the compositor emits are exactly ``multiply``, ``screen``,
``overlay``, ``color_burn``. Any other string raises ``ValueError``.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from PIL import Image

BlendMode = Literal["multiply", "screen", "overlay", "color_burn"]

# The four blend keys the compositor emits. Any other string raises
# ValueError at dispatch — a typo like "Overlay" or "colour_burn" would
# silently produce color_burn with a fallback branch, which defeats the
# single-source-of-truth goal of this module.
_VALID_MODES: frozenset[str] = frozenset(
    ("multiply", "screen", "overlay", "color_burn")
)


class CompositorBlendHelper:
    """Namespace class for the shared non-normal blend-mode math."""

    @staticmethod
    def blend_nonnormal(
        base_img: Image.Image, overlay_img: Image.Image, mode: BlendMode
    ) -> Image.Image:
        """Blend *overlay_img* over *base_img* with a non-normal Photoshop mode.

        Both images must be RGBA and the same size. Enforced at runtime;
        a 2D (mode L) array or a size mismatch raises ``ValueError``.

        Blend formulas (Photoshop standard, per channel, 0-1 range):
        - multiply:    b * s
        - screen:      1 - (1-b)*(1-s)
        - overlay:     base<0.5 ? 2*b*s : 1-2*(1-b)*(1-s)
        - color_burn:  1 - min(1, (1-b)/s), with eps guard on s=0

        The result is the straight-alpha source-over composite. The W3C
        compositing model for a non-normal blend where *base* may itself be
        partially transparent is (per channel, all in 0-1 range):

        ::

            t = 1 - src_a
            out_a = base_a + src_a * (1 - base_a)

            if out_a > 0:
                base_rgb' = base_rgb / base_a          (un-premultiply;
                    undefined at base_a == 0 but multiplied by base_a in
                    the next step, so the product stays 0 — no NaN)
                Bb = base_rgb' * t * base_a + s        (blend applied to
                    base's opaque color, weighted by base_a)
                delta = Bb - s
                out_rgb = s + base_a * delta           (== Bb, algebraically)
            else:
                out_rgb = 0

        The Bb formulation is used here because it is numerically stable at
        the base_a == 0 boundary: base_rgb' * base_a collapses to
        base_rgb / base_a * base_a → base_rgb * 0 = 0 with no NaN or
        inf, so no special-casing of the transparent-base corner is needed.
        The algebraically identical ``s + base_a*(Bb - s)`` form is the one
        in the W3C spec; this is the same expression with Bb expanded.

        When base is fully opaque (``base_a == 1``) this reduces exactly to
        the simpler ``out_rgb = base_rgb * (1 - src_a) + Bb * src_a``.
        Rounding: numpy ``round()`` uses half-to-even; the hardware
        glBlendFunc path rounds via float→unorm conversion, so the two
        backends can differ by up to 1 LSB at .5 boundaries — internal
        parity, not Photoshop parity.
        """
        if base_img.mode != "RGBA":
            raise ValueError(
                f"base_img must be mode RGBA, got {base_img.mode}"
            )
        if overlay_img.mode != "RGBA":
            raise ValueError(
                f"overlay_img must be mode RGBA, got {overlay_img.mode}"
            )
        if base_img.size != overlay_img.size:
            raise ValueError(
                f"base_img {base_img.size} != overlay_img {overlay_img.size}"
            )
        if mode not in _VALID_MODES:
            raise ValueError(
                f"Unknown blend mode {mode!r}; "
                f"expected one of: {sorted(_VALID_MODES)}"
            )
        # ``blend_nonnormal`` takes a ``BlendMode`` Literal but call sites
        # (e.g. ``_blend_nonnormal`` in the software rasterizer, and the
        # GPU-path CPU composite fallback) still pass ``str`` from
        # ``SceneLayer.blend_mode`` (typed ``str = "normal"``). The runtime
        # check above is the enforcement point; this cast narrows the type
        # for the signature without widening the public data model.
        mode = mode  # type: ignore[assignment]

        base_arr = np.asarray(base_img, dtype=np.float32) / 255.0
        ovl_arr = np.asarray(overlay_img, dtype=np.float32) / 255.0
        base_a = base_arr[..., 3:4]
        src_a = ovl_arr[..., 3:4]
        base_rgb = base_arr[..., :3]
        ovl_rgb = ovl_arr[..., :3]

        t = 1.0 - src_a
        out_a = base_a + src_a * (1.0 - base_a)

        eps = 1e-5
        if mode == "multiply":
            blended = base_rgb * ovl_rgb
        elif mode == "screen":
            blended = 1.0 - (1.0 - base_rgb) * (1.0 - ovl_rgb)
        elif mode == "overlay":
            blended = np.where(
                base_rgb < 0.5,
                2.0 * base_rgb * ovl_rgb,
                1.0 - 2.0 * (1.0 - base_rgb) * (1.0 - ovl_rgb),
            )
        else:  # color_burn
            # 1 - min(1, (1-b)/s). s=0 (black overlay) burns base toward
            # black (white base stays white: 0/0 → NaN → 0 via nan_to_num,
            # so b=1 → 1-0=1). s=1 (white overlay): (1-b)/1 → 1-(1-b)=b →
            # identity. The eps in the denominator is the actual
            # divide-by-zero protection. Do not remove it without a safe
            # divide.
            ratio = (1.0 - base_rgb) / (ovl_rgb + eps)
            ratio = np.nan_to_num(ratio, nan=0.0, posinf=0.0, neginf=0.0)
            blended = np.clip(1.0 - ratio, 0.0, 1.0)
            blended = np.where(ovl_rgb >= 1.0 - eps, base_rgb, blended)

        # W3C compositing model for non-normal blends where base may be
        # partially transparent. Straight-alpha inputs; the result is
        # straight-alpha output.
        #
        #   t = 1 - src_a
        #   out_a = base_a + src_a * (1 - base_a)
        #   delta = blended - ovl_rgb
        #   blend_eff = ovl_rgb + base_a * delta
        #   premul = base_a * t * base_rgb + src_a * blend_eff
        #   out_rgb = premul / out_a   (0 when out_a == 0)
        #
        # When base_a == 1 (opaque base):
        #   out_a = 1 + src_a*(0) = 1
        #   delta = blended - ovl_rgb
        #   blend_eff = ovl_rgb + 1*(blended - ovl_rgb) = blended
        #   premul = 1*t*base_rgb + src_a*blended = base_rgb*(1-src_a) + src_a*blended
        #   out_rgb = premul / 1 = base_rgb*(1-src_a) + src_a*blended  ✓
        #
        # When base_a == 0 (fully transparent base):
        #   out_a = 0 + src_a = src_a
        #   delta = blended - ovl_rgb
        #   blend_eff = ovl_rgb + 0*(...) = ovl_rgb
        #   premul = 0*t*base_rgb + src_a*ovl_rgb = src_a*ovl_rgb
        #   out_rgb = src_a*ovl_rgb / src_a = ovl_rgb  ✓
        delta = blended - ovl_rgb
        blend_eff = ovl_rgb + base_a * delta
        premul = base_a * t * base_rgb + src_a * blend_eff
        out_rgb = np.where(out_a > 0, premul / np.maximum(out_a, 1e-8), 0.0)

        out = np.concatenate([out_rgb, out_a], axis=-1)
        # uint8 HxWx4 infers mode RGBA; explicit mode kwarg was removed
        # (deprecated in Pillow 10.4, removed in Pillow 12).
        return Image.fromarray((out * 255.0).round().astype(np.uint8))


# Module-level alias so existing call sites keep working unchanged.
blend_nonnormal = CompositorBlendHelper.blend_nonnormal

__all__ = [
    "BlendMode",
    "CompositorBlendHelper",
    "blend_nonnormal",
]
