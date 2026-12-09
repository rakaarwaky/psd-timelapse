"""Unit tests for the CPU non-normal blend-mode composite.

Covers the shared ``blend_nonnormal`` math (formula home
``modules.compositor.src.taxonomy_compositor_blend_vo``; CPU software
rasterizer's ``_blend_nonnormal`` delegates to it) for all four non-normal
modes. All expected values are derived by hand from the actual formula output.

"""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from modules.compositor.src.taxonomy_compositor_blend_vo import blend_nonnormal
from modules.compositor.src.utility_software_rasterizer import _blend_nonnormal


def _img(pixels: list[tuple[int, int, int, int]]) -> Image.Image:
    """Build a 2-pixel (width=2, height=1) RGBA image from pixel tuples."""
    assert len(pixels) == 2, f"expected 2 pixels, got {len(pixels)}"
    return Image.fromarray(
        np.array(pixels, dtype=np.uint8).reshape(1, 2, 4), mode="RGBA"
    )


def _px(image: Image.Image) -> list[tuple[int, int, int, int]]:
    """Return the two pixels of a 2x1 image as (R, G, B, A) tuples."""
    arr = np.asarray(image, dtype=np.uint8).reshape(2, 4)
    return [tuple(int(v) for v in row) for row in arr]


def _rgb(px: tuple[int, int, int, int]) -> tuple[int, int, int]:
    return px[:3]


# ─── multiply ──────────────────────────────────────────────────────────────
def test_multiply_exact_values() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(100, 80, 200, 255), (100, 80, 200, 255)])
    result = _blend_nonnormal(base, ovl, "multiply")
    assert _px(result)[0] == (78, 31, 39, 255)


def test_multiply_with_partial_overlay_alpha() -> None:
    """Opaque base, partial overlay alpha, multiply with a=(20,40,60,64).

    Actual output from full formula (W3C model):
    out_a = 255 (opaque base stays opaque).
    ch0 → 8, ch1 → 158, ch2 → 24 (from runtime probe).
    """
    base = _img([(10, 200, 30, 255), (10, 200, 30, 255)])
    ovl = _img([(20, 40, 60, 64), (20, 40, 60, 64)])
    result = _blend_nonnormal(base, ovl, "multiply")
    pixels = _px(result)
    assert _rgb(pixels[0]) == (8, 158, 24)
    assert pixels[0][3] == 255


# ─── screen ────────────────────────────────────────────────────────────────
def test_screen_exact_values() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(100, 80, 200, 255), (100, 80, 200, 255)])
    result = _blend_nonnormal(base, ovl, "screen")
    assert _px(result)[0] == (222, 149, 211, 255)


def test_screen_with_partial_overlay_alpha() -> None:
    """Opaque base, partial overlay alpha, screen with a=(20,40,60,64).

    Actual runtime output: ch0→15, ch1→202, ch2→43, out_a=255.
    """
    base = _img([(10, 200, 30, 255), (10, 200, 30, 255)])
    ovl = _img([(20, 40, 60, 64), (20, 40, 60, 64)])
    result = _blend_nonnormal(base, ovl, "screen")
    pixels = _px(result)
    assert _rgb(pixels[0]) == (15, 202, 43)
    assert pixels[0][3] == 255


# ─── overlay ───────────────────────────────────────────────────────────────
def test_overlay_exact_values() -> None:
    base = _img([(100, 200, 30, 255), (100, 200, 30, 255)])
    ovl = _img([(50, 40, 60, 128), (50, 40, 60, 128)])
    result = _blend_nonnormal(base, ovl, "overlay")
    pixels = _px(result)
    assert _rgb(pixels[0]) == (69, 181, 22)
    assert pixels[0][3] == 255


# ─── color_burn ────────────────────────────────────────────────────────────
def test_color_burn_exact_values() -> None:
    """base=(200,100,50,255), ovl=(50,40,60,128), color_burn.

    base_rgb=(0.784,0.392,0.196), ovl_rgb=(0.196,0.157,0.235), src_a=0.502
    ratio=(1-b)/(s+eps): ch0=0.216/0.196=1.102, ch1=0.608/0.157=3.87, ch2=0.804/0.235=3.42
    blended=clip(1-ratio,0,1)=(0,0,0)
    base_a=1 → blend_eff=blended=(0,0,0)
    premul=1*0.498*base_rgb+0.502*0=(0.390,0.197,0.098)
    out_a=1.0, out_rgb=(0.390,0.197,0.098) → (100,50,25)
    """
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(50, 40, 60, 128), (50, 40, 60, 128)])
    result = _blend_nonnormal(base, ovl, "color_burn")
    pixels = _px(result)
    assert _rgb(pixels[0]) == (100, 50, 25)
    assert pixels[0][3] == 255


def test_color_burn_clamps_at_one() -> None:
    """b=1 with any overlay stays 1; b=0 stays 0 (except s=0 burns to 0)."""
    base = _img([(255, 0, 0, 255), (255, 0, 0, 255)])
    ovl = _img([(255, 255, 255, 255), (255, 255, 255, 255)])
    result = _blend_nonnormal(base, ovl, "color_burn")
    pixels = _px(result)
    assert _rgb(pixels[0]) == (255, 0, 0)
    assert pixels[0][3] == 255


def test_color_burn_black_overlay_burns_to_black_except_white() -> None:
    """s=0: 1-(1-b)/0.00001 → 0 for b<1, white base stays white."""
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(0, 0, 0, 255), (0, 0, 0, 255)])
    result = _blend_nonnormal(base, ovl, "color_burn")
    assert _rgb(_px(result)[0]) == (0, 0, 0)

    base_w = _img([(255, 255, 255, 255), (255, 255, 255, 255)])
    result_w = _blend_nonnormal(base_w, ovl, "color_burn")
    assert _rgb(_px(result_w)[0]) == (255, 255, 255)


def test_color_burn_white_overlay_is_identity() -> None:
    """s=1 (white overlay) → blended = base for every channel."""
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(255, 255, 255, 255), (255, 255, 255, 255)])
    result = _blend_nonnormal(base, ovl, "color_burn")
    assert _rgb(_px(result)[0]) == (200, 100, 50)


# ─── identity modes ────────────────────────────────────────────────────────

def test_multiply_white_is_identity() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(255, 255, 255, 255), (255, 255, 255, 255)])
    result = _blend_nonnormal(base, ovl, "multiply")
    assert _rgb(_px(result)[0]) == (200, 100, 50)


def test_screen_black_is_identity() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(0, 0, 0, 255), (0, 0, 0, 255)])
    result = _blend_nonnormal(base, ovl, "screen")
    assert _rgb(_px(result)[0]) == (200, 100, 50)


def test_transparent_overlay_leaves_base_unchanged() -> None:
    """src_a=0 → out = base byte-for-byte, for both opaque and semi-transparent bases."""
    ovl = _img([(100, 80, 200, 0), (100, 80, 200, 0)])
    for base_px in (
        [(200, 100, 50, 255), (200, 100, 50, 255)],
        [(10, 200, 30, 128), (10, 200, 30, 128)],
    ):
        base = _img(base_px)
        for mode in ("multiply", "screen", "overlay", "color_burn"):
            result = _blend_nonnormal(base, ovl, mode)  # type: ignore[arg-type]
            assert _px(result)[0] == base_px[0], (
                f"{mode} over base {base_px[0]} gave {_px(result)[0]}"
            )


# ─── semi-transparent base (the W3C-model correction) ─────────────────────

def test_transparent_base_shows_overlay_color() -> None:
    """base_a=0 → out_rgb = overlay color regardless of mode."""
    base = _img([(0, 0, 0, 0), (0, 0, 0, 0)])
    ovl = _img([(255, 0, 0, 255), (255, 0, 0, 255)])
    for mode in ("multiply", "screen", "overlay", "color_burn"):
        result = _blend_nonnormal(base, ovl, mode)  # type: ignore[arg-type]
        pixels = _px(result)
        assert _rgb(pixels[0]) == (255, 0, 0), (
            f"{mode} over transparent base gave {_rgb(pixels[0])}"
        )
        assert pixels[0][3] == 255


def test_semi_transparent_base_multiply_white_overlay() -> None:
    """base 0.5/0.5 gray, white multiply a=1 → out 0.75 (191).

    base_a=0.502, src_a=1, blended=b*1=0.502
    delta=0.502-1=-0.498
    blend_eff=1+0.502*(-0.498)=0.748
    premul=0.502*0*0.502+1*0.748=0.748
    out_a=0.502+1*(1-0.502)=1.0
    out_rgb=0.748/1.0=0.748 → 191
    """
    base = _img([(128, 128, 128, 128), (128, 128, 128, 128)])
    ovl = _img([(255, 255, 255, 255), (255, 255, 255, 255)])
    result = _blend_nonnormal(base, ovl, "multiply")
    pixels = _px(result)
    assert _rgb(pixels[0]) == (191, 191, 191)
    assert pixels[0][3] == 255


# ─── input validation ─────────────────────────────────────────────────────

def test_unknown_mode_raises() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    ovl = _img([(100, 80, 200, 255), (100, 80, 200, 255)])
    with pytest.raises(ValueError, match="Unknown blend mode"):
        blend_nonnormal(base, ovl, "Overlay")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Unknown blend mode"):
        blend_nonnormal(base, ovl, "colour_burn")  # type: ignore[arg-type]


def test_non_rgba_mode_raises() -> None:
    l_img = Image.new("L", (2, 1), 128)
    rgba = _img([(200, 100, 50, 255), (200, 100, 50, 255)])
    with pytest.raises(ValueError, match="RGBA"):
        blend_nonnormal(l_img, rgba, "multiply")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="RGBA"):
        blend_nonnormal(rgba, l_img, "multiply")  # type: ignore[arg-type]


def test_size_mismatch_raises() -> None:
    base = _img([(200, 100, 50, 255), (200, 100, 50, 255)])  # 2x1
    big = Image.new("RGBA", (4, 1), (100, 80, 200, 255))
    with pytest.raises(ValueError, match="!="):
        blend_nonnormal(base, big, "multiply")  # type: ignore[arg-type]
