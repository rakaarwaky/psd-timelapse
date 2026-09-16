"""WP-07 shell guards: certified pixels, palette identity, and the cache split.

The Photoshop shell is burned into every certified frame, so these tests pin what
a refactor may not move: the palette values, the icon widths and type sizes the
1080x1920 frame is built from, and the split between the shared static base and
the repainted Layers rows band. WP-07's layout work (uniform icon scale,
type-scale floors, ratio-based controls row) may only move pixels at
non-certified sizes, so the certified geometry is asserted by value instead of
against a golden image.
"""

from collections.abc import Iterator, Mapping, Sequence
from inspect import signature
from pathlib import Path
from typing import Final

import pytest
from PIL import Image, ImageDraw

from modules.compositor.src import utility_debug_visualizer as visualizer
from modules.compositor.src import utility_photoshop_ui as shell
from modules.shared.src.compositor.taxonomy_compositor_constant import (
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
from modules.shared.src.compositor.taxonomy_compositor_error import (
    PhotoshopUiAssetError,
)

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
    """Give every manifest layer a flat image, keyed by name only.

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
        str(layer["name"]): (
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
    return shell.prepare_photoshop_ui_shell(
        manifest,
        _images(manifest),
        frame_index,
        size,
        document_rect or shell.photoshop_document_rect(size),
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
    """Clear the module caches so call counts and cache keys stay meaningful."""
    shell._static_shell_cache.clear()
    shell._ROWS_CACHE.clear()
    shell._THUMBNAIL_CACHE.clear()
    shell._ICON_FALLBACK_CACHE.clear()
    shell._load_icon.cache_clear()
    shell._font.cache_clear()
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
    assert shell.uniform_scale(CERTIFIED_SIZE) == pytest.approx(1.2)
    assert shell.icon_edge(LEFT_TOOLBAR_ICON_PX, CERTIFIED_SIZE) == 28
    assert shell.icon_edge(SIDEBAR_ICON_PX, CERTIFIED_SIZE) == 26
    assert shell.icon_edge(LAYERS_FOOTER_ICON_PX, CERTIFIED_SIZE) == 24
    assert shell.scaled_font("display", CERTIFIED_SIZE[0]).size == 19
    assert shell.scaled_font("title", CERTIFIED_SIZE[0]).size == 24
    assert shell.scaled_font("body", CERTIFIED_SIZE[0]).size == 23
    assert shell.scaled_font("caption", CERTIFIED_SIZE[0]).size == 18
    assert shell._layers_rows_region(CERTIFIED_SIZE) == (
        0,
        CERTIFIED_ROWS_TOP,
        CERTIFIED_SIZE[0],
        CERTIFIED_SIZE[1],
    )
    assert shell._layer_row_height(CERTIFIED_SIZE) == CERTIFIED_ROW_HEIGHT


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
    assert list(shell._static_shell_cache) == [CERTIFIED_SIZE]
    assert _render(manifest, 0).getpixel((6, 6)) != (1, 2, 3, 255)
    _render(manifest, 0, (720, 1280))
    assert set(shell._static_shell_cache) == {CERTIFIED_SIZE, (720, 1280)}


def test_rows_cache_hit_skips_the_manifest_rebuild(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A repeated cache key must not copy the manifest again (TECHLEAD P4)."""
    manifest = _manifest(3)
    _render(manifest, 0)
    builds: list[int] = []
    original = shell.held_ui_manifest

    def _counting(
        layers: Sequence[Mapping[str, object]], total_frames: int
    ) -> tuple[dict[str, object], ...]:
        builds.append(len(layers))
        return original(layers, total_frames)

    monkeypatch.setattr(shell, "held_ui_manifest", _counting)
    _render(manifest, 0)
    assert builds == []
    _render(_manifest(3, "other"), 0)
    assert builds == [3]


def test_viewport_position_is_not_part_of_the_shell_key() -> None:
    """A camera viewport that moves between frames must not rebuild the chrome."""
    shifted = _render(_manifest(2), 0, document_rect=(0, 0, 10, 10))
    standard = _render(_manifest(2), 0)
    assert shifted.tobytes() == standard.tobytes()


def test_cached_thumbnail_is_returned_without_a_copy() -> None:
    """A cache hit hands back the cached image, not a fresh allocation (P-1)."""
    source = Image.new("RGBA", (128, 128), (10, 20, 30, 255))
    first = shell._get_layer_thumbnail(source, 32, 32)
    assert shell._get_layer_thumbnail(source, 32, 32) is first
    assert list(shell._THUMBNAIL_CACHE) == [(id(source), 32, 32)]


def test_reused_source_address_cannot_serve_another_layers_thumbnail() -> None:
    """COMP-04: a stale entry under a recycled id() is evicted, not trusted.

    CPython reuses the address of a freed object, so an ``id()`` key alone can
    point one layer's request at another layer's cached thumbnail. The forged
    entry below is exactly that collision; the identity check must catch it.
    """
    source_a = Image.new("RGBA", (128, 128), (1, 2, 3, 255))
    thumbnail_a = shell._get_layer_thumbnail(source_a, 32, 32)
    source_b = Image.new("RGBA", (64, 64), (200, 0, 0, 255))
    shell._THUMBNAIL_CACHE[(id(source_b), 32, 32)] = (source_a, thumbnail_a)
    fresh = shell._get_layer_thumbnail(source_b, 32, 32)
    assert fresh is not thumbnail_a
    assert fresh.size == (32, 32)
    stored_source, stored_thumbnail = shell._THUMBNAIL_CACHE[(id(source_b), 32, 32)]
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
    monkeypatch.setattr(shell, "get_logger", lambda: recorder, raising=False)
    first = shell._load_icon("toolbar", "icon_absent_for_test.png", (28, 28))
    assert first.size == (28, 28)
    assert first.getpixel((14, 14))[3] == 0
    assert shell._load_icon("toolbar", "icon_absent_for_test.png", (28, 28)) is first
    assert len(warnings) == 1
    assert "icon_absent_for_test.png" in warnings[0]


def test_optional_icons_that_ship_still_load() -> None:
    """The fallback must not become the normal path for a shipped icon."""
    icon = shell._load_icon("toolbar", "icon_move.png", (28, 28))
    assert icon.size == (28, 28)
    assert icon.getbbox() is not None


def test_missing_structural_asset_still_raises() -> None:
    """The header logo has no neutral substitute, so it fails loudly."""
    with pytest.raises(PhotoshopUiAssetError, match="header logo"):
        shell._load_structural_asset(Path("does-not-exist.png"), "header logo")


def test_font_cache_key_has_no_bold_dimension() -> None:
    """The discarded bold flag used to double the font cache (A-4, P-3)."""
    assert list(signature(shell._font).parameters) == ["size"]
    assert shell._font(24) is shell._font(24)


def test_overflow_badge_names_the_rows_the_panel_cannot_show(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rows past the panel bottom are reported instead of vanishing (L-2)."""
    visible_rows = _manifest(CERTIFIED_ROW_CAPACITY, "row")
    fitted = _render(visible_rows, 0)
    overflowed = _manifest(CERTIFIED_ROW_CAPACITY + 3, "hidden") + visible_rows
    badge = _render(overflowed, 0)

    drawn = _DrawnText().install(monkeypatch)
    shell._ROWS_CACHE.clear()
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
    shell._ROWS_CACHE.clear()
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
    shell._ROWS_CACHE.clear()
    _render(manifest, 0)
    cuts = [text for text in drawn.texts if text.startswith("brush-stroke")]
    assert cuts, drawn.texts
    assert cuts[0].endswith("…")
    assert len(cuts[0]) < len(long_name)


def test_fit_layer_name_marks_both_limits() -> None:
    """The ellipsis covers the character cap and the row width alike."""
    font = shell.scaled_font("title", CERTIFIED_SIZE[0])
    assert shell._fit_layer_name("sleeve", font, 400) == "sleeve"
    assert shell._fit_layer_name("s" * 80, font, 100_000) == "s" * 50 + "…"
    narrow = shell._fit_layer_name("s" * 80, font, 400)
    assert narrow.endswith("…")
    assert 0 < font.getlength(narrow) <= 400
    assert shell._fit_layer_name("s" * 80, font, 0) == "s" * 50 + "…"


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
        image, shell.photoshop_safe_area_geometry((540, 960)), frame_index=3, fps=30.0
    )
    ink = sum(1 for pixel in image.getdata() if pixel[:3] == DEBUG_INK[:3])
    assert ink > 5_000, ink
    assert image.getbbox() is not None
