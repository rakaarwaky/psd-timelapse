"""Unit tests for the CPU non-normal blend-mode composite.

Covers the shared ``blend_nonnormal`` math (the formula home is
``modules.shared.src.taxonomy_compositor_blend_vo``; the CPU software
rasterizer's ``_blend_nonnormal`` delegates to it) for all four non-normal
modes with hand-crafted 2-pixel RGBA images, asserting exact expected RGB
values:

* multiply / screen — via PIL.ImageChops semantics;
* overlay / color_burn — via the hand-rolled Photoshop formulas
  (per channel, base < 0.5 → 2*b*s, else 1 - 2*(1-b)*(1-s);
   color_burn → b / (1 - s + eps) clamped to [0, 1]).

The result is the source-over composite ``base*(1-src_a) + blended*src_a``
on RGB with alpha ``base_a + src_a*(1-base_a)``.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from modules.shared.src.utility_software_rasterizer import _blend_nonnormal


def _img(pixels: list[tuple[int, int, int, int]]) -> Image.Image:
    """Build a 2-pixel (width=2, height=1) RGBA image from pixel tuples.

    The pixels list must contain exactly 2 tuples, one per column.
    """
    assert len(pixels) == 2, f"expected 2 pixels, got {len(pixels)}"
    return Image.fromarray(
        np.array(pixels, dtype=np.uint8).reshape(1, 2, 4), mode="RGBA"
    )


def _px(image: Image.Image) -> list[tuple[int, int, int, int]]:
    """Return the two pixels of a 2x1 image as (R, G, B, A) tuples."""
    arr = np.asarray(image, dtype=np.uint8).reshape(2, 4)
    return [tuple(int(v) for v in row) for row in arr]


# ─── multiply (PIL.ImageChops.multiply semantics) ─────────────────────────
# base = (200, 100, 50, 255)  ovl = (100, 80, 200, 255)
# multiply: b*s/255 → (78, 31, 39); alpha 255.

def test_multiply_exact_values() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(100, 80, 200, 255), (100, 80, 200, 255)])
    result = _blend_nonnormal(base, ovl, "multiply")
    assert _px(result)[0] == (78, 31, 39, 255)


def test_multiply_with_partial_alpha() -> None:
    base = _img([(10, 200, 30, 128), (10, 200, 30, 128)])
    ovl = _img([(20, 40, 60, 64), (20, 40, 60, 64)])
    result = _blend_nonnormal(base, ovl, "multiply")
    pixels = _px(result)
    # ImageChops.multiply keeps all 4 channels:
    #   RGB = base*ovl/255 = (0, 31, 7); alpha = 128*64/255 ≈ 32.
    assert pixels[0][:3] == (0, 31, 7)
    assert pixels[0][3] == 32


# ─── screen (PIL.ImageChops.screen semantics) ─────────────────────────────
# base = (200, 100, 50, 255)  ovl = (100, 80, 200, 255)
# screen: 1-(1-b)(1-s) → (222, 149, 211); alpha 255.

def test_screen_exact_values() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(100, 80, 200, 255), (100, 80, 200, 255)])
    result = _blend_nonnormal(base, ovl, "screen")
    assert _px(result)[0] == (222, 149, 211, 255)


def test_screen_with_partial_alpha() -> None:
    base = _img([(10, 200, 30, 128), (10, 200, 30, 128)])
    ovl = _img([(20, 40, 60, 64), (20, 40, 60, 64)])
    result = _blend_nonnormal(base, ovl, "screen")
    pixels = _px(result)
    # ImageChops.screen: 1-(1-b)(1-s) per channel on 0-255 values.
    #   ch0: 1-(245*235/65025)=30.95→30  ch1: 1-(55*215/65025)=209.1→209
    #   ch2: 1-(225*195/65025)=82.8→83  alpha: 1-(127*191/65025)=159.5→160
    assert pixels[0][:3] == (30, 209, 83)
    assert pixels[0][3] == 160


# ─── overlay (hand-rolled Photoshop formula) ───────────────────────────────
# base=(100,200,30,255) ovl=(50,40,60,128)  src_a=128/255≈0.502
# 0-1: base=(0.392,0.784,0.118) ovl=(0.196,0.157,0.235)
#   ch0: base<0.5 → 2*0.392*0.196=0.1536
#   ch1: base≥0.5 → 1-2*(0.216)(0.843)=0.638
#   ch2: base<0.5 → 2*0.118*0.235=0.0553
# out = base*(1-src_a) + blended*src_a:
#   ch0: 0.392*0.498 + 0.1536*0.502 ≈ 0.270 → 69
#   ch1: 0.784*0.498 + 0.638*0.502  ≈ 0.709 → 181
#   ch2: 0.118*0.498 + 0.0553*0.502 ≈ 0.0863 → 22
# alpha = 255 + 128*(1-255/255) = 255

def test_overlay_exact_values() -> None:
    base = _img([(100, 200, 30, 255), (100, 200, 30, 255)])
    ovl = _img([(50, 40, 60, 128), (50, 40, 60, 128)])
    result = _blend_nonnormal(base, ovl, "overlay")
    pixels = _px(result)
    assert pixels[0][:3] == (69, 181, 22)
    assert pixels[0][3] == 255


# ─── color_burn (hand-rolled Photoshop formula) ────────────────────────────
# base=(200,100,50,255) ovl=(50,40,60,128)  src_a=128/255≈0.502
# 0-1: base=(0.784,0.392,0.196) ovl=(0.196,0.157,0.235)
#   color_burn: b/(1-s+eps)
#   ch0: 0.784/0.804 ≈ 0.975; ch1: 0.392/0.843 ≈ 0.465; ch2: 0.196/0.765 ≈ 0.256
# out = base*(1-src_a) + blended*src_a:
#   ch0: 0.784*0.498 + 0.975*0.502 ≈ 0.880 → 224
#   ch1: 0.392*0.498 + 0.465*0.502 ≈ 0.429 → 109
#   ch2: 0.196*0.498 + 0.256*0.502 ≈ 0.226 → 58
# alpha = 255

def test_color_burn_exact_values() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(50, 40, 60, 128), (50, 40, 60, 128)])
    result = _blend_nonnormal(base, ovl, "color_burn")
    pixels = _px(result)
    assert pixels[0][:3] == (224, 109, 58)
    assert pixels[0][3] == 255


def test_color_burn_clamps_at_one() -> None:
    """A base channel at 1.0 with any overlay stays at 1.0 (clamped)."""
    base = _img([(255, 0, 0, 255), (255, 0, 0, 255)])
    ovl = _img([(255, 255, 255, 255), (255, 255, 255, 255)])
    result = _blend_nonnormal(base, ovl, "color_burn")
    pixels = _px(result)
    # ch0: 1.0/(1-1+eps) → 1.0/eps → clamped to 1.0 → 255
    # ch1, ch2: 0.0/(1-1+eps) → 0.0 → 0
    assert pixels[0][:3] == (255, 0, 0)
    assert pixels[0][3] == 255


def test_transparent_overlay_leaves_base_unchanged() -> None:
    """src_a=0 → out = base for overlay and color_burn (the CPU formula path)."""
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(100, 80, 200, 0), (100, 80, 200, 0)])
    for mode in ("overlay", "color_burn"):
        result = _blend_nonnormal(base, ovl, mode)
        pixels = _px(result)
        assert pixels[0][:3] == (200, 100, 50), f"{mode} altered base"
        assert pixels[0][3] == 255, f"{mode} altered alpha"
