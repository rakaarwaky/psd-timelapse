"""Tests for the debug visualizer that now lives in the debug member.

The two tests moved here from ``modules/compositor/tests/unit_compositor_photoshop_ui_shell.py``
because the ``utility_debug_visualizer`` module was relocated into ``modules/debug``.
They assert that the debug overlay's neutral tokens stay in lockstep with the
Photoshop UI palette constants that the compositor still owns.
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
    PHOTOSHOP_UI_PALETTE,
    TILE_SIZE,
)
from modules.debug.src import utility_debug_visualizer as visualizer


def test_debug_visualizer_neutral_tokens_come_from_the_palette() -> None:
    """The overlay shares the shell neutrals instead of a second set (V-4)."""
    assert DEBUG_INK == PHOTOSHOP_UI_PALETTE.text_primary
    assert DEBUG_PLATE_FILL[:3] == PHOTOSHOP_UI_PALETTE.surface_base[:3]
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
