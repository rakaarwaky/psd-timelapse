"""WP-07 shell guards: certified pixels, palette identity, and the cache split.

The Photoshop shell is burned into every certified frame, so these tests pin what
a refactor may not move: the palette values, the icon widths and type sizes the
1080x1920 frame is built from, and the split between the shared static base and
the repainted Layers rows band. WP-07's layout work (uniform icon scale,
type-scale floors, ratio-based controls row) may only move pixels at
non-certified sizes, so the certified geometry is asserted by value instead of
against a golden image.

The caches those guards reach into belong to ``CapabilitiesPhotoshopUI``, not to
the drawing utilities: a utility is stateless, so the rasters live on the one
instance per container that produces them (X-M1) and are bounded by a byte
budget as well as an entry count (X-M2).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from inspect import signature
from pathlib import Path
from typing import Final

import pytest
from PIL import Image, ImageDraw

from modules.compositor.src import capabilities_photoshop_ui
from modules.compositor.src import utility_debug_visualizer as visualizer
from modules.compositor.src import utility_photoshop_assets as assets
from modules.compositor.src import utility_photoshop_layers as layers
from modules.shared.src import utility_photoshop_geometry as geometry
from modules.shared.src.taxonomy_compositor_constant import (
    ACCENT_COLOR,
    BORDER_COLOR,
    CANVAS_COLOR,
    DEBUG_CENTER_CROSS,
    DEBUG_CHECKER_DARK,
    DEBUG_CHECKER_LIGHT,
    DEBUG_INK,
    DEBUG_PLATE_FILL,
    DEBUG_REGION_OUTLINES,
    LAYERS_FOOTER_ICON_PX,
    LEFT_TOOLBAR_ICON_PX,
    MUTED_COLOR,
    PANEL_COLOR,
    PHOTOSHOP_UI_PALETTE,
    SELECTED_COLOR,
    SIDEBAR_ICON_PX,
    TEXT_COLOR,
    TILE_SIZE,
    TOOLBAR_COLOR,
)
from modules.shared.src.taxonomy_compositor_error import (
    PhotoshopUiAssetError,
)
from modules.shared.src.taxonomy_compositor_vo import CanvasRect

CERTIFIED_SIZE: Final = (1080, 1920)
CERTIFIED_ROWS_TOP: Final = 1535
CERTIFIED_ROW_HEIGHT: Final = 79
CERTIFIED_ROW_CAPACITY: Final = 4
TOTAL_FRAMES: Final = 101

# Copied out of the constants file as it stood before the palette was introduced,
# so a semantic rename cannot quietly re-tint a certified frame.
PRE_REFACTOR_COLORS: Final = {
    "CANVAS_COLOR": (83, 83, 83, 255),
    "PANEL_COLOR": (38, 38, 38, 255),
    "TOOLBAR_COLOR": (43, 43, 43, 255),
    "BORDER_COLOR": (62, 62, 62, 255),
    "TEXT_COLOR": (224, 224, 224, 255),
    "MUTED_COLOR": (149, 149, 149, 255),
    "ACCENT_COLOR": (38, 128, 235, 255),
    "SELECTED_COLOR": (61, 61, 61, 255),
}

# The shell under test: one instance, exactly as the container builds it. The
# autouse fixture below resets its caches between tests.
_SHELL = capabilities_photoshop_ui.CapabilitiesPhotoshopUI()


def _manifest(count: int, prefix: str = "layer") -> list[dict[str, object]]:
    """Build a manifest whose rows stay visible for the whole render."""
    return [
        {
            "id": f"{prefix}-{index}",
            "name": f"{prefix}_{index}",
            "animation_type": "drag",
            "visible_range": [0, TOTAL_FRAMES - 1],
            "hold_after_animation": True,
        }
        for index in range(count)
    ]


def _images(
    manifest: Sequence[Mapping[str, object]],
) -> dict[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Give every manifest layer a flat image, keyed by stable layer id.

    The colour derives from the name so two manifests that share layer names
    render identical rows, which is what the overflow-badge comparison needs.
    """
    swatches = (
        (220, 40, 40, 255),
        (40, 220, 40, 255),
        (40, 40, 220, 255),
        (220, 220, 40, 255),
    )
    return {
        str(layer["id"]): (
            (0, 0, 64, 64),
            Image.new(
                "RGBA",
                (64, 64),
                swatches[sum(str(layer["name"]).encode()) % len(swatches)],
            ),
        )
        for layer in manifest
    }


def _render(
    manifest: Sequence[Mapping[str, object]],
    frame_index: int,
    size: tuple[int, int] = CERTIFIED_SIZE,
    document_rect: tuple[int, int, int, int] | None = None,
) -> Image.Image:
    """Render one shell frame at an output size."""
    return _SHELL.generate_photoshop_ui(
        manifest,
        _images(manifest),
        frame_index,
        size,
        CanvasRect(*(document_rect or geometry.photoshop_document_rect(size))),
        TOTAL_FRAMES,
    )


class _DrawnText:
    """Collect the strings a render draws, without changing the render."""

    def __init__(self) -> None:
        self.texts: list[str] = []

    def install(self, monkeypatch: pytest.MonkeyPatch) -> _DrawnText:
        """Replace ``ImageDraw.ImageDraw.text`` for the rest of the test."""
        original = ImageDraw.ImageDraw.text

        def _record(canvas: object, *args: object, **kwargs: object) -> object:
            if len(args) > 1 and isinstance(args[1], str):
                self.texts.append(args[1])
            elif isinstance(kwargs.get("text"), str):
                self.texts.append(kwargs["text"])
            return original(canvas, *args, **kwargs)

        monkeypatch.setattr(ImageDraw.ImageDraw, "text", _record)
        return self


@pytest.fixture(autouse=True)
def _isolated_caches() -> Iterator[None]:
    """Clear the shell's caches so call counts and cache keys stay meaningful."""
    _SHELL._static_shell_cache.clear()
    _SHELL._layer_rows_cache.clear()
    _SHELL._thumbnail_cache.clear()
    _SHELL._icon_fallback_cache.clear()
    assets._load_icon.cache_clear()
    assets._font.cache_clear()
    yield


@pytest.mark.parametrize("name", sorted(PRE_REFACTOR_COLORS))
def test_legacy_colour_names_keep_their_pre_refactor_values(name: str) -> None:
    """Every structural colour name still resolves to its original tuple."""
    resolved: Mapping[str, tuple[int, int, int, int]] = {
        "CANVAS_COLOR": CANVAS_COLOR,
        "PANEL_COLOR": PANEL_COLOR,
        "TOOLBAR_COLOR": TOOLBAR_COLOR,
        "BORDER_COLOR": BORDER_COLOR,
        "TEXT_COLOR": TEXT_COLOR,
        "MUTED_COLOR": MUTED_COLOR,
        "ACCENT_COLOR": ACCENT_COLOR,
        "SELECTED_COLOR": SELECTED_COLOR,
    }
    assert resolved[name] == PRE_REFACTOR_COLORS[name]


def test_legacy_colour_names_alias_exactly_one_palette_field() -> None:
    """The semantic palette is the single source the structural names point at."""
    assert CANVAS_COLOR == PHOTOSHOP_UI_PALETTE.viewport_backdrop
    assert PANEL_COLOR == PHOTOSHOP_UI_PALETTE.surface_base
    assert TOOLBAR_COLOR == PHOTOSHOP_UI_PALETTE.surface_raised
    assert BORDER_COLOR == PHOTOSHOP_UI_PALETTE.border_default
    assert TEXT_COLOR == PHOTOSHOP_UI_PALETTE.text_primary
    assert MUTED_COLOR == PHOTOSHOP_UI_PALETTE.text_muted
    assert ACCENT_COLOR == PHOTOSHOP_UI_PALETTE.accent_primary
    assert SELECTED_COLOR == PHOTOSHOP_UI_PALETTE.surface_selected


def test_certified_shell_renders_without_exception() -> None:
    """The 1080x1920 reference frame renders for every frame of a render."""
    manifest = _manifest(CERTIFIED_ROW_CAPACITY)
    frame = _render(manifest, 0)
    for frame_index in (0, 1, 2, 5, 9):
        frame = _render(manifest, frame_index)
        assert frame.size == CERTIFIED_SIZE
        assert frame.mode == "RGBA"
    # The viewport stays transparent: the compositor paints the document there.
    assert frame.getpixel((CERTIFIED_SIZE[0] // 2, 900)) == (0, 0, 0, 0)
    assert frame.getpixel((5, 5))[3] == 255


def test_certified_layout_matches_pre_refactor_geometry() -> None:
    """Uniform icon scale and the type scale reproduce the certified edges."""
    assert geometry.uniform_scale(CERTIFIED_SIZE) == pytest.approx(1.2)
    assert geometry.icon_edge(LEFT_TOOLBAR_ICON_PX, CERTIFIED_SIZE) == 28
    assert geometry.icon_edge(SIDEBAR_ICON_PX, CERTIFIED_SIZE) == 26
    assert geometry.icon_edge(LAYERS_FOOTER_ICON_PX, CERTIFIED_SIZE) == 24
    assert assets.scaled_font("display", CERTIFIED_SIZE[0]).size == 19
    assert assets.scaled_font("title", CERTIFIED_SIZE[0]).size == 24
    assert assets.scaled_font("body", CERTIFIED_SIZE[0]).size == 23
    assert assets.scaled_font("caption", CERTIFIED_SIZE[0]).size == 18
    assert geometry.layers_rows_region(CERTIFIED_SIZE) == (
        0,
        CERTIFIED_ROWS_TOP,
        CERTIFIED_SIZE[0],
        CERTIFIED_SIZE[1],
    )
    assert geometry.layer_row_height(CERTIFIED_SIZE) == CERTIFIED_ROW_HEIGHT


def test_resolved_shell_layout_matches_the_certified_frame() -> None:
    """The one layout instance the painters share carries the certified edges."""
    layout = geometry.shell_layout(CERTIFIED_SIZE)
    assert layout.rows_top == CERTIFIED_ROWS_TOP
    assert layout.rows_region == geometry.layers_rows_region(CERTIFIED_SIZE)
    assert layout.panel_bounds == (0, 1358, 1080, 1920)
    assert layout.document_viewport == geometry.photoshop_document_rect(CERTIFIED_SIZE)
    assert layout.row_height == CERTIFIED_ROW_HEIGHT
    assert layout.row_thumbnail_px == 64
    safe_area = geometry.photoshop_safe_area_geometry(CERTIFIED_SIZE)
    assert safe_area["layers_panel"] == layout.panel_bounds
    assert safe_area["document_viewport"] == layout.document_viewport
    assert safe_area["header"][3] == layout.header_height


def test_layer_toggle_repaints_only_the_rows_region() -> None:
    """A visibility change must leave header, toolbars, tabs and footer alone."""
    manifest = _manifest(3)
    shown = _render(manifest, 0)
    hidden = _render(
        [{**layer, "visible_range": [5, TOTAL_FRAMES - 1]} for layer in manifest],
        0,
    )
    above_rows = (0, 0, CERTIFIED_SIZE[0], CERTIFIED_ROWS_TOP)
    assert shown.crop(above_rows).tobytes() == hidden.crop(above_rows).tobytes()
    rows_band = (0, CERTIFIED_ROWS_TOP, CERTIFIED_SIZE[0], CERTIFIED_SIZE[1])
    assert shown.crop(rows_band).tobytes() != hidden.crop(rows_band).tobytes()


def test_static_shell_base_is_cached_per_output_size() -> None:
    """One base per output size, handed out as a copy no caller can corrupt."""
    manifest = _manifest(2)
    first = _render(manifest, 0)
    first.putpixel((6, 6), (1, 2, 3, 255))
    assert list(_SHELL._static_shell_cache) == [CERTIFIED_SIZE]
    assert _render(manifest, 0).getpixel((6, 6)) != (1, 2, 3, 255)
    _render(manifest, 0, (720, 1280))
    assert set(_SHELL._static_shell_cache) == {CERTIFIED_SIZE, (720, 1280)}


def test_rows_cache_hit_skips_the_manifest_rebuild(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A repeated cache key must not copy the manifest again (TECHLEAD P4)."""
    manifest = _manifest(3)
    images = _images(manifest)
    _SHELL._layer_rows_cache.clear()
    _render_with_images(manifest, images, 0)
    builds: list[int] = []
    original = capabilities_photoshop_ui.held_ui_manifest

    def _counting(
        layers: Sequence[Mapping[str, object]], total_frames: int
    ) -> tuple[dict[str, object], ...]:
        builds.append(len(layers))
        return original(layers, total_frames)

    monkeypatch.setattr(capabilities_photoshop_ui, "held_ui_manifest", _counting)
    # Re-render against the very same manifest and the very same image
    # objects: the panel content stamp keys on id(image), so identical inputs
    # must hit the rows cache and skip the manifest rebuild.
    _render_with_images(manifest, images, 0)
    assert builds == []
    # A second manifest with different ids must miss the rows cache even
    # though the source-image objects are shared: the stamp carries the
    # (id, name) pairs, so only the manifest identity keeps the key stable.
    builds.clear()
    _render_with_images(_manifest(3, "other"), _images(_manifest(3, "other")), 0)
    assert builds == [3]


def _render_with_images(
    manifest: Sequence[Mapping[str, object]],
    images: Mapping[str, tuple[tuple[int, int, int, int], Image.Image]],
    frame_index: int,
    size: tuple[int, int] = CERTIFIED_SIZE,
) -> Image.Image:
    """Render one shell frame against an explicit image mapping."""
    return _SHELL.generate_photoshop_ui(
        manifest,
        images,
        frame_index,
        size,
        CanvasRect(*geometry.photoshop_document_rect(size)),
        TOTAL_FRAMES,
    )


def test_sequential_documents_do_not_serve_stale_rows() -> None:
    """BE-006/BE-010: one instance, two PSDs with colliding ids and names.

    Both documents share the same layer ids, names and visibility, but the
    second's ``layer_images`` carries different pixel data. The rows band
    must rebuild from the second document's artwork instead of serving the
    first document's cached strip (review/3 BE-006, BE-010).
    """
    manifest = _manifest(2)
    document_a = _images(manifest)
    # Same manifest, different artwork: fresh Image objects under the same ids.
    red = (255, 0, 0, 255)
    blue = (0, 0, 255, 255)
    document_b = {
        "layer-0": (
            (0, 0, 64, 64),
            Image.new("RGBA", (64, 64), red),
        ),
        "layer-1": (
            (0, 0, 64, 64),
            Image.new("RGBA", (64, 64), blue),
        ),
    }
    _SHELL._layer_rows_cache.clear()
    # Scene A: warm the rows cache with document A's pixels.
    _SHELL.generate_photoshop_ui(
        manifest,
        document_a,
        0,
        CERTIFIED_SIZE,
        CanvasRect(*geometry.photoshop_document_rect(CERTIFIED_SIZE)),
        TOTAL_FRAMES,
    )
    assert len(_SHELL._layer_rows_cache) == 1
    # Scene B: same manifest shape, colliding ids/names, different pixels.
    frame_b = _SHELL.generate_photoshop_ui(
        manifest,
        document_b,
        0,
        CERTIFIED_SIZE,
        CanvasRect(*geometry.photoshop_document_rect(CERTIFIED_SIZE)),
        TOTAL_FRAMES,
    )
    assert isinstance(frame_b, Image.Image)
    assert len(_SHELL._layer_rows_cache) == 2
    # The second key must distinguish itself by source-image identity, so the
    # stamp tuple carries int (id(image)) entries, not just (id, name) pairs.
    second_key = next(iter(reversed(list(_SHELL._layer_rows_cache))))
    stamp = second_key[3]
    assert any(isinstance(entry, int) for entry in stamp)


def test_viewport_position_is_not_part_of_the_shell_key() -> None:
    """A camera viewport that moves between frames must not rebuild the chrome."""
    shifted = _render(_manifest(2), 0, document_rect=(0, 0, 10, 10))
    standard = _render(_manifest(2), 0)
    assert shifted.tobytes() == standard.tobytes()


def test_cached_thumbnail_is_returned_without_a_copy() -> None:
    """A cache hit hands back the cached image, not a fresh allocation (P-1)."""
    source = Image.new("RGBA", (128, 128), (10, 20, 30, 255))
    cache = _SHELL._thumbnail_cache
    first = layers._get_layer_thumbnail(cache, source, 32, 32)
    assert layers._get_layer_thumbnail(cache, source, 32, 32) is first
    assert list(cache) == [(id(source), 32, 32)]


def test_reused_source_address_cannot_serve_another_layers_thumbnail() -> None:
    """COMP-04: a stale entry under a recycled id() is evicted, not trusted.

    CPython reuses the address of a freed object, so an ``id()`` key alone can
    point one layer's request at another layer's cached thumbnail. The forged
    entry below is exactly that collision; the identity check must catch it.
    """
    cache = _SHELL._thumbnail_cache
    source_a = Image.new("RGBA", (128, 128), (1, 2, 3, 255))
    thumbnail_a = layers._get_layer_thumbnail(cache, source_a, 32, 32)
    source_b = Image.new("RGBA", (64, 64), (200, 0, 0, 255))
    cache[(id(source_b), 32, 32)] = (source_a, thumbnail_a)
    fresh = layers._get_layer_thumbnail(cache, source_b, 32, 32)
    assert fresh is not thumbnail_a
    assert fresh.size == (32, 32)
    stored_source, stored_thumbnail = cache[(id(source_b), 32, 32)]
    assert stored_source is source_b
    assert stored_thumbnail is fresh


def test_missing_optional_icon_degrades_to_transparent_placeholder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One absent decorative PNG cannot kill a frame (FRD FR-002, V-1)."""
    warnings: list[str] = []

    class _RecordingLogger:
        def warning(self, message: str, *args: object) -> None:
            warnings.append(message % args)

    recorder = _RecordingLogger()
    monkeypatch.setattr(assets, "_LOGGER", recorder)
    cache = _SHELL._icon_fallback_cache
    first = assets.load_ui_icon(cache, "toolbar", "icon_absent_for_test.png", (28, 28))
    assert first.size == (28, 28)
    assert first.getpixel((14, 14))[3] == 0
    assert (
        assets.load_ui_icon(cache, "toolbar", "icon_absent_for_test.png", (28, 28))
        is first
    )
    assert len(warnings) == 1
    assert "icon_absent_for_test.png" in warnings[0]


def test_optional_icons_that_ship_still_load() -> None:
    """The fallback must not become the normal path for a shipped icon."""
    icon = assets.load_ui_icon(
        _SHELL._icon_fallback_cache, "toolbar", "icon_move.png", (28, 28)
    )
    assert icon.size == (28, 28)
    assert icon.getbbox() is not None


def test_missing_structural_asset_still_raises() -> None:
    """The header logo has no neutral substitute, so it fails loudly."""
    with pytest.raises(PhotoshopUiAssetError, match="header logo"):
        assets._load_structural_asset(Path("does-not-exist.png"), "header logo")


def test_font_cache_key_has_no_bold_dimension() -> None:
    """The discarded bold flag used to double the font cache (A-4, P-3)."""
    assert list(signature(assets._font).parameters) == ["size"]
    assert assets._font(24) is assets._font(24)


def test_shell_caches_belong_to_the_capability_and_not_the_utilities() -> None:
    """X-M1: no drawing utility may hold shell rasters as module state.

    A module-level cache is shared by every container in the process, so a second
    session evicts - and is served by - the first one's frames. The four raster
    caches now live on the instance, which is why two instances above all stay
    empty until their own frames are rendered.
    """
    for module in (geometry, assets, layers, capabilities_photoshop_ui):
        for name in (
            "_static_shell_cache",
            "_ROWS_CACHE",
            "_THUMBNAIL_CACHE",
            "_ICON_FALLBACK_CACHE",
        ):
            assert not hasattr(module, name), f"{module.__name__} still owns {name}"

    second = capabilities_photoshop_ui.CapabilitiesPhotoshopUI()
    try:
        for index in range(2):
            _render(_manifest(2), index)
        assert _SHELL._static_shell_cache and _SHELL._layer_rows_cache
        for cache in (
            second._static_shell_cache,
            second._layer_rows_cache,
            second._thumbnail_cache,
            second._icon_fallback_cache,
        ):
            assert not cache
        assert (
            second._static_shell_cache is not _SHELL._static_shell_cache
            and second._layer_rows_cache is not _SHELL._layer_rows_cache
        )
    finally:
        second._static_shell_cache.clear()
        second._layer_rows_cache.clear()


def test_overflow_badge_names_the_rows_the_panel_cannot_show(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rows past the panel bottom are reported instead of vanishing (L-2)."""
    visible_rows = _manifest(CERTIFIED_ROW_CAPACITY, "row")
    fitted = _render(visible_rows, 0)
    overflowed = _manifest(CERTIFIED_ROW_CAPACITY + 3, "hidden") + visible_rows
    badge = _render(overflowed, 0)

    drawn = _DrawnText().install(monkeypatch)
    _SHELL._layer_rows_cache.clear()
    _render(overflowed, 0)
    assert [text for text in drawn.texts if text.startswith("+")] == [
        f"+{CERTIFIED_ROW_CAPACITY + 3} more layers"
    ]

    rows_band = (
        0,
        CERTIFIED_ROWS_TOP,
        CERTIFIED_SIZE[0],
        CERTIFIED_ROWS_TOP + CERTIFIED_ROW_CAPACITY * CERTIFIED_ROW_HEIGHT,
    )
    assert fitted.crop(rows_band).tobytes() == badge.crop(rows_band).tobytes()
    below_rows = (0, rows_band[3], CERTIFIED_SIZE[0], CERTIFIED_SIZE[1])
    assert fitted.crop(below_rows).tobytes() != badge.crop(below_rows).tobytes()


def test_names_that_fit_are_drawn_without_an_ellipsis(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Short names reach the row untouched."""
    manifest = _manifest(1, "sleeve")
    _render(manifest, 0)
    drawn = _DrawnText().install(monkeypatch)
    _SHELL._layer_rows_cache.clear()
    _render(manifest, 0)
    assert [text for text in drawn.texts if text.startswith("sleeve_")] == ["sleeve_0"]


def test_truncated_layer_names_end_with_an_ellipsis(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cut name shows the cut instead of running past the panel edge (A-5)."""
    long_name = "brush-stroke-outline-for-the-front-hoodie-print-panel-0123456789"
    manifest = _manifest(1, "decoy") + [
        {
            "id": "long-name",
            "name": long_name,
            "animation_type": "none",
            "visible_range": [0, TOTAL_FRAMES - 1],
            "hold_after_animation": True,
        }
    ]
    _render(manifest, 0)
    drawn = _DrawnText().install(monkeypatch)
    _SHELL._layer_rows_cache.clear()
    _render(manifest, 0)
    cuts = [text for text in drawn.texts if text.startswith("brush-stroke")]
    assert cuts, drawn.texts
    assert cuts[0].endswith("…")
    assert len(cuts[0]) < len(long_name)


def test_fit_layer_name_marks_both_limits() -> None:
    """The ellipsis covers the character cap and the row width alike."""
    font = assets.scaled_font("title", CERTIFIED_SIZE[0])
    assert layers._fit_layer_name("sleeve", font, 400) == "sleeve"
    assert layers._fit_layer_name("s" * 80, font, 100_000) == "s" * 50 + "…"
    narrow = layers._fit_layer_name("s" * 80, font, 400)
    assert narrow.endswith("…")
    assert 0 < font.getlength(narrow) <= 400
    assert layers._fit_layer_name("s" * 80, font, 0) == "s" * 50 + "…"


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
