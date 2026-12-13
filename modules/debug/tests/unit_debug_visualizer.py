"""Tests for the debug visualizer that now lives in the debug member.

They assert that the debug overlay's neutral tokens and the precomputed
safe-area geometry it paints stay consistent.
"""

from __future__ import annotations

from modules.compositor.src import utility_photoshop_geometry as geometry
from modules.compositor.src.taxonomy_compositor_constant import (
    DEBUG_CENTER_CROSS,
    DEBUG_CHECKER_DARK,
    DEBUG_CHECKER_LIGHT,
    DEBUG_INK,
    DEBUG_PLATE_FILL,
    DEBUG_REGION_OUTLINES,
    TILE_SIZE,
)
from modules.debug.src import utility_debug_visualizer as visualizer


def test_debug_visualizer_neutral_tokens_come_from_the_palette() -> None:
    """The overlay uses its own neutral tokens, independent of any shell palette."""
    assert DEBUG_INK == (224, 224, 224, 255)
    assert DEBUG_PLATE_FILL[:3] == (38, 38, 38)
    assert DEBUG_PLATE_FILL[3] == 230
    assert DEBUG_REGION_OUTLINES["header"][0] == (255, 110, 110, 255)
    assert DEBUG_CENTER_CROSS == (235, 35, 45, 255)


def test_debug_visualizer_paints_with_those_tokens() -> None:
    """A debug frame keeps its checkerboard and takes its ink from the palette."""
    image = visualizer.checkerboard((540, 960))
    assert image.getpixel((0, 0)) == DEBUG_CHECKER_LIGHT
    assert image.getpixel((TILE_SIZE, 0)) == DEBUG_CHECKER_DARK
    visualizer.draw_safe_area_grid(
        image,
        geometry.photoshop_safe_area_geometry((540, 960)),
        frame_index=3,
        fps=30.0,
    )
    ink = sum(1 for pixel in image.get_flattened_data() if pixel[:3] == DEBUG_INK[:3])
    assert ink > 5_000, ink
    assert image.getbbox() is not None
