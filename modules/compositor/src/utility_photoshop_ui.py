"""Photoshop shell UI  compositor."""

import functools
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from modules.shared.src.common.taxonomy_logging_vo import get_logger
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    BLEND_FIELD_LEFT_RATIO,
    BLEND_FIELD_RIGHT_RATIO,
    BLEND_FIELD_TEXT_RATIO,
    CONTROLS_EDGE_INSET_PX,
    CONTROLS_MIN_GUTTER_PX,
    DOCUMENT_FILL_SCALE,
    DOCUMENT_RECT,
    DYNAMIC_SHELL_CACHE_LIMIT,
    ICON_MIN_PX,
    LAYER_NAME_ELLIPSIS,
    LAYER_NAME_MAX_CHARS,
    LAYER_ROW_HEIGHT,
    LAYERS_FOOTER_ICON_PX,
    LAYERS_OVERFLOW_INSET_PX,
    LAYERS_PANEL_MAX_HEIGHT_RATIO,
    LAYERS_PANEL_WIDTH_RATIO,
    LAYERS_ROW_TEXT_TRAILING_PX,
    LEFT_TOOLBAR_ICON_PX,
    LEFT_TOOLBAR_ICONS,
    LEFT_TOOLBAR_RIGHT,
    LEFT_TOOLBAR_YS,
    MIN_LAYERS_PANEL_HEIGHT,
    OPACITY_LABEL_RATIO,
    OPACITY_VALUE_RATIO,
    REFERENCE_SIZE,
    RIGHT_TOOLBAR_LEFT,
    SIDEBAR_ICON_PX,
    SIDEBAR_ICONS,
    SIDEBAR_YS,
    STATIC_SHELL_CACHE_LIMIT,
    THUMBNAIL_CACHE_LIMIT,
    TYPE_SCALE,
    VIEWPORT_TRANSPARENT,
    WORKSPACE_TOP,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    PHOTOSHOP_UI_PALETTE as PALETTE,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    PhotoshopUiAssetError,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    clean_layer_name,
    is_layer_active_at_frame,
    lru_lookup,
    lru_store,
    validate_positive_size,
    validate_visible_range,
)


def _scale_rect(
    rect: tuple[int, int, int, int], output_size: tuple[int, int]
) -> tuple[int, int, int, int]:
    """Map a reference-space rectangle into output pixels.

    X and Y scale independently on purpose: the document viewport must adapt to
    the output ratio (FRD FR-002/FR-004), so a uniform factor would either clip
    the artwork or leave a matte. Icons do not use this helper - see
    ``icon_edge`` for the uniform scale that keeps them proportional.
    """
    scale_x = output_size[0] / REFERENCE_SIZE[0]
    scale_y = output_size[1] / REFERENCE_SIZE[1]
    return (
        round(rect[0] * scale_x),
        round(rect[1] * scale_y),
        round(rect[2] * scale_x),
        round(rect[3] * scale_y),
    )


def uniform_scale(output_size: tuple[int, int]) -> float:
    """Return the single scale factor shared by both axes of the shell chrome."""
    return min(
        output_size[0] / REFERENCE_SIZE[0],
        output_size[1] / REFERENCE_SIZE[1],
    )


def icon_edge(reference_px: int, output_size: tuple[int, int]) -> int:
    """Return one icon edge, scaled uniformly so it never outgrows its grid cell.

    Icon edges followed ``output_size[0]`` while the columns holding them follow
    ``output_size[1]``, so at the certified 1080x1920 output the glyphs grew
    1.53x against a 1.20x pitch (L-1). The reference edges in
    ``taxonomy_compositor_constant`` are calibrated at 1080x1920 - where the
    uniform factor is 1.2 - to reproduce the widths the old formulas produced.
    """
    return max(ICON_MIN_PX, round(reference_px * uniform_scale(output_size)))


def scaled_font(
    token: str, output_width: int
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Return the shell font for one ``TYPE_SCALE`` token at an output width (V-2)."""
    try:
        typeface = TYPE_SCALE[token]
    except KeyError as exc:  # pragma: no cover - programming error
        raise ValueError(f"unknown typography token: {token}") from exc
    reference_px = typeface.reference_px * output_width / REFERENCE_SIZE[0]
    return _font(max(typeface.min_px, round(reference_px)))


def photoshop_document_rect(output_size: tuple[int, int]) -> tuple[int, int, int, int]:
    """Return the adaptive Photoshop document viewport above the Layers panel."""
    left, top, right, _ = _scale_rect(DOCUMENT_RECT, output_size)
    return left, top, right, _layers_panel_bounds(output_size)[1]


def _layers_panel_bounds(output_size: tuple[int, int]) -> tuple[int, int, int, int]:
    """Return the bottom Layers panel band, kept below the document viewport.

    The band's natural height scales with the canvas width, so on landscape or
    short layouts it can overrun the frame and lift its top edge above the
    document viewport, inverting the safe-area rects. It is capped at
    ``LAYERS_PANEL_MAX_HEIGHT_RATIO`` of the output height so the top never
    rises above the document top (X-C3).
    """
    width, height = output_size
    panel_height = min(
        round(height * LAYERS_PANEL_MAX_HEIGHT_RATIO),
        max(
            round(MIN_LAYERS_PANEL_HEIGHT),
            round(width * LAYERS_PANEL_WIDTH_RATIO),
        ),
    )
    return 0, height - panel_height, width, height


def _panel_tab_height(output_size: tuple[int, int]) -> int:
    return max(34, round(36 * output_size[1] / REFERENCE_SIZE[1]))


def _panel_controls_height(output_size: tuple[int, int]) -> int:
    return max(92, round(112 * output_size[1] / REFERENCE_SIZE[1]))


def _panel_footer_height(output_size: tuple[int, int]) -> int:
    return max(62, round(64 * output_size[1] / REFERENCE_SIZE[1]))


def _layer_row_height(output_size: tuple[int, int]) -> int:
    return max(54, round(LAYER_ROW_HEIGHT * output_size[1] / REFERENCE_SIZE[1]))


def _layer_row_thumbnail_size(output_size: tuple[int, int]) -> int:
    return max(32, round(42 * output_size[0] / REFERENCE_SIZE[0]))


def _layers_rows_top(output_size: tuple[int, int]) -> int:
    """Return the first row's top edge, below the tabs and the controls row."""
    return (
        _layers_panel_bounds(output_size)[1]
        + _panel_tab_height(output_size)
        + _panel_controls_height(output_size)
    )


def _layers_rows_region(output_size: tuple[int, int]) -> tuple[int, int, int, int]:
    """Return the Layers rows band, clamped inside the frame.

    Everything the shell draws above and below this band depends on the output
    size alone, so it is the only region a visibility change repaints (P-2).
    """
    width, height = output_size
    panel_bottom = _layers_panel_bounds(output_size)[3]
    top = max(0, min(_layers_rows_top(output_size), height))
    return 0, top, width, max(top, min(panel_bottom, height))


@functools.lru_cache(maxsize=64)
def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Return the shell face at one pixel size.

    The cache key is the size and nothing else. A ``bold`` flag used to ride
    along in that key and be discarded in the body, so ``bold=True`` and
    ``bold=False`` allocated two entries for one font (A-4/P-3). InterVariable
    is a variable font with no separate bold file in ``assets/fonts`` and no
    caller asked for a second weight, so the dead dimension is removed rather
    than half-implemented.
    """
    path = _asset_path("fonts", "InterVariable.ttf")
    if path.is_file():
        return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def _asset_path(*parts: str) -> Path:
    return Path(__file__).resolve().parents[3] / "assets" / Path(*parts)


# Neutral fallback for optional decorative assets (FRD FR-002 edge case), cached
# per size so a permanently missing icon costs one dict lookup per frame instead
# of the filesystem re-hit and re-raise the old code produced (V-1, C-4).
_ICON_FALLBACK_CACHE: dict[tuple[int, int], Image.Image] = {}


def _transparent_fallback(size: tuple[int, int]) -> Image.Image:
    """Return the cached fully transparent placeholder of one size."""
    cached = _ICON_FALLBACK_CACHE.get(size)
    if cached is None:
        cached = Image.new("RGBA", size, VIEWPORT_TRANSPARENT)
        _ICON_FALLBACK_CACHE[size] = cached
    return cached


@functools.lru_cache(maxsize=128)
def _load_icon(category: str, name: str, size: tuple[int, int]) -> Image.Image:
    """Load one optional decorative UI icon, or its neutral fallback.

    FRD FR-002 requires a missing optional decorative asset to degrade to the
    documented neutral fallback without changing viewport geometry. Every icon
    the shell draws is decorative: header, toolbars, Layers panel and viewport
    frame are built from rectangles and lines, so no single PNG can make a frame
    unrenderable. ``PhotoshopUiAssetError`` stays reserved for assets the shell
    cannot be redrawn without, which is structural (``_load_structural_asset``).
    """
    path = _asset_path("ui_icons", category, name)
    if not path.is_file():
        get_logger().warning(
            "Photoshop UI icon missing, neutral fallback in use: %s", path
        )
        return _transparent_fallback(size)
    return Image.open(path).convert("RGBA").resize(size, Image.Resampling.BILINEAR)


def _load_structural_asset(path: Path, role: str) -> Image.Image:
    """Load an asset the shell cannot substitute a placeholder for (FR-002)."""
    if not path.is_file():
        raise PhotoshopUiAssetError(f"Photoshop {role} asset is missing: {path}")
    return Image.open(path).convert("RGBA")


_THUMBNAIL_CACHE: OrderedDict[
    tuple[int, int, int], tuple[Image.Image, Image.Image]
] = OrderedDict()


def _get_layer_thumbnail(raw_image: Image.Image, thumb_w: int, thumb_h: int) -> Image.Image:
    """Return the cached thumbnail for a layer, without copying on a hit (P-1).

    The key carries the source's ``id()``, and CPython reuses the address of a
    freed object, so an entry also holds the source image and a hit is served
    only after an identity check (COMP-04): a stale entry whose source is not
    *this* object is evicted and recomputed, never handed to another layer.

    Callers composite the result and must not mutate it; the only caller is
    ``_paste_row_thumbnail``, which reads it through ``alpha_composite``. A copy
    on every hit allocated a fresh image per row per frame - over 1 200
    identical allocations across a 315-frame four-layer render.
    """
    cache_key = (id(raw_image), thumb_w, thumb_h)
    cached = lru_lookup(_THUMBNAIL_CACHE, cache_key)
    if cached is not None:
        source, thumbnail = cached
        if source is raw_image:
            return thumbnail
        _THUMBNAIL_CACHE.pop(cache_key, None)
    thumbnail = raw_image.convert("RGBA").resize((thumb_w, thumb_h), Image.Resampling.BILINEAR)
    lru_store(_THUMBNAIL_CACHE, cache_key, (raw_image, thumbnail), THUMBNAIL_CACHE_LIMIT)
    return thumbnail


def _paste_icon(
    canvas: Image.Image, icon: Image.Image, position: tuple[int, int]
) -> None:
    canvas.alpha_composite(icon, dest=position)


def _draw_header_chrome(
    draw: ImageDraw.ImageDraw, output_size: tuple[int, int], header_height: int
) -> None:
    """Fill the header bar and stroke its bottom border."""
    draw.rectangle((0, 0, output_size[0], header_height), fill=PALETTE.surface_header)
    draw.line(
        (0, header_height - 1, output_size[0], header_height - 1),
        fill=PALETTE.border_default,
        width=2,
    )


def _paste_header_logo(
    shell: Image.Image, output_size: tuple[int, int], header_height: int
) -> None:
    """Composite the framed Ps logo into the header's left edge."""
    logo_box = max(34, round(output_size[0] * 0.042))
    logo = _load_structural_asset(
        _asset_path("ui_icons", "header", "Ps_logo.png"), "logo"
    )
    logo.thumbnail((logo_box - 10, logo_box - 10), Image.Resampling.LANCZOS)
    logo_frame = Image.new("RGBA", (logo_box, logo_box), PALETTE.brand_block)
    logo_frame.alpha_composite(
        logo, dest=((logo_box - logo.width) // 2, (logo_box - logo.height) // 2)
    )
    shell.alpha_composite(
        logo_frame,
        dest=(round(output_size[0] * 0.028), round((header_height - logo_box) / 2)),
    )


def _draw_window_controls(
    draw: ImageDraw.ImageDraw,
    control_left: int,
    control_right: int,
    control_top: int,
    control_bottom: int,
    icon_half: int,
) -> None:
    """Stroke segment separators and the undo, redo and share glyphs in the pod."""
    center_y = (control_top + control_bottom) // 2
    segment_width = (control_right - control_left) // 3
    for separator in (control_left + segment_width, control_left + segment_width * 2):
        draw.line(
            (separator, control_top + 8, separator, control_bottom - 8),
            fill=PALETTE.border_default,
            width=2,
        )
    undo_center = control_left + segment_width // 2
    redo_center = control_left + segment_width + segment_width // 2
    share_center = control_left + segment_width * 2 + segment_width // 2
    share_top = center_y - 13
    share_bottom = center_y + 13
    glyph_segments = (
        (undo_center + icon_half, center_y, undo_center - icon_half + 5, center_y),
        (undo_center - icon_half + 5, center_y, undo_center + 2, center_y - 9),
        (undo_center - icon_half + 5, center_y, undo_center + 2, center_y + 9),
        (redo_center - icon_half, center_y, redo_center + icon_half - 5, center_y),
        (redo_center + icon_half - 5, center_y, redo_center - 2, center_y - 9),
        (redo_center + icon_half - 5, center_y, redo_center - 2, center_y + 9),
        (share_center, share_bottom, share_center, share_top),
        (share_center, share_top, share_center - 9, share_top + 10),
        (share_center, share_top, share_center + 9, share_top + 10),
        (share_center - 15, share_bottom, share_center + 15, share_bottom),
        (share_center - 15, share_bottom, share_center - 15, share_bottom - 9),
        (share_center + 15, share_bottom, share_center + 15, share_bottom - 9),
    )
    for segment in glyph_segments:
        draw.line(segment, fill=PALETTE.glyph_primary, width=4)


def _draw_native_header(shell: Image.Image, output_size: tuple[int, int]) -> None:
    draw = ImageDraw.Draw(shell, "RGBA")
    header_height = max(64, round(output_size[0] * 0.074))
    _draw_header_chrome(draw, output_size, header_height)
    _paste_header_logo(shell, output_size, header_height)
    draw.text(
        (round(output_size[0] * 0.095), round(header_height * 0.34)),
        "Menu  ⌄",
        font=scaled_font("display", output_size[0]),
        fill=PALETTE.text_primary,
    )
    control_left = round(output_size[0] * 0.64)
    control_top = round(header_height * 0.12)
    control_right = round(output_size[0] * 0.93)
    control_bottom = header_height - control_top
    draw.rounded_rectangle(
        (control_left, control_top, control_right, control_bottom),
        radius=8,
        fill=PALETTE.surface_base,
        outline=PALETTE.border_default,
        width=2,
    )
    _draw_window_controls(
        draw,
        control_left,
        control_right,
        control_top,
        control_bottom,
        max(12, round(output_size[0] * 0.014)),
    )


def _toolbar_icon_column(
    shell: Image.Image,
    output_size: tuple[int, int],
    left: int,
    right: int,
    icons: tuple[str, ...],
    ys: tuple[int, ...],
    icon_size: int,
    category: str,
) -> None:
    """Paste one vertical strip of icons centered between left and right."""
    x = left + (right - left - icon_size) // 2
    for name, reference_y in zip(icons, ys):
        icon = _load_icon(category, name, (icon_size, icon_size))
        y = round(reference_y * output_size[1] / REFERENCE_SIZE[1])
        _paste_icon(shell, icon, (x, y))


def _draw_narrow_toolbars(shell: Image.Image, output_size: tuple[int, int]) -> None:
    draw = ImageDraw.Draw(shell, "RGBA")
    workspace_bottom = _layers_panel_bounds(output_size)[3]
    left, top, right, _ = _scale_rect(
        (0, WORKSPACE_TOP, LEFT_TOOLBAR_RIGHT, REFERENCE_SIZE[1]), output_size
    )
    draw.rectangle((left, top, right, workspace_bottom), fill=PALETTE.surface_raised)
    right_left, _, right_right, _ = _scale_rect(
        (RIGHT_TOOLBAR_LEFT, WORKSPACE_TOP, REFERENCE_SIZE[0], REFERENCE_SIZE[1]),
        output_size,
    )
    draw.rectangle(
        (right_left, top, right_right, workspace_bottom), fill=PALETTE.surface_base
    )
    _toolbar_icon_column(
        shell,
        output_size,
        left,
        right,
        LEFT_TOOLBAR_ICONS,
        LEFT_TOOLBAR_YS,
        icon_edge(LEFT_TOOLBAR_ICON_PX, output_size),
        "toolbar",
    )
    sidebar_size = icon_edge(SIDEBAR_ICON_PX, output_size)
    sidebar_x = right_left + max(8, round((right_right - right_left - sidebar_size) / 2))
    _toolbar_icon_column(
        shell,
        output_size,
        sidebar_x,
        sidebar_x + sidebar_size,
        SIDEBAR_ICONS,
        SIDEBAR_YS,
        sidebar_size,
        "sidebar",
    )


def _draw_panel_tabs(
    draw: ImageDraw.ImageDraw,
    panel_left: int,
    panel_top: int,
    panel_right: int,
    tab_height: int,
    text_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    small_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    output_size: tuple[int, int],
) -> None:
    """Draw the Layers/Channels/Paths tab strip with its accent underline."""
    draw.rectangle(
        (panel_left, panel_top, panel_right, panel_top + tab_height),
        fill=PALETTE.surface_tab_strip,
    )
    draw.text(
        (panel_left + 24, panel_top + 10), "Layers", font=text_font, fill=PALETTE.text_primary
    )
    draw.text(
        (panel_left + 150, panel_top + 10), "Channels", font=text_font, fill=PALETTE.text_muted
    )
    draw.text(
        (panel_left + 285, panel_top + 10), "Paths", font=text_font, fill=PALETTE.text_muted
    )
    draw.line(
        (panel_left + 18, panel_top + tab_height - 3, panel_left + 155, panel_top + tab_height - 3),
        fill=PALETTE.accent_primary,
        width=max(2, round(output_size[0] / 540)),
    )
    _draw_panel_controls_row(
        draw, panel_left, panel_top, panel_right, tab_height, small_font, output_size
    )


def _draw_panel_controls_row(
    draw: ImageDraw.ImageDraw,
    panel_left: int,
    panel_top: int,
    panel_right: int,
    tab_height: int,
    small_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    output_size: tuple[int, int],
) -> None:
    """Draw the blend-mode, opacity and lock controls under the tabs.

    The blend field, the ``OPACITY`` label and its value sit at panel-width
    ratios (L-4). Their offsets used to be absolute pixels, so ``100%`` landed at
    ``panel_left + 800`` whatever the panel was, and ran off the row below
    roughly 900 px. The ratios are calibrated against those offsets, which keeps
    the certified 1080-wide panel exactly where it was.
    """
    controls_top = panel_top + tab_height
    panel_width = panel_right - panel_left
    draw.rectangle(
        (panel_left, controls_top, panel_right, controls_top + _panel_controls_height(output_size)),
        fill=PALETTE.surface_base,
    )
    field_left = panel_left + max(
        CONTROLS_EDGE_INSET_PX, round(panel_width * BLEND_FIELD_LEFT_RATIO)
    )
    opacity_left = panel_left + round(panel_width * OPACITY_LABEL_RATIO)
    field_right = min(
        panel_left + round(panel_width * BLEND_FIELD_RIGHT_RATIO),
        opacity_left - CONTROLS_MIN_GUTTER_PX,
    )
    field_right = max(field_right, field_left + CONTROLS_MIN_GUTTER_PX)
    draw.rounded_rectangle(
        (field_left, controls_top + 18, field_right, controls_top + 58),
        radius=4,
        fill=PALETTE.control_field,
        outline=PALETTE.control_field_border,
    )
    draw.text(
        (panel_left + round(panel_width * BLEND_FIELD_TEXT_RATIO), controls_top + 28),
        "Normal",
        font=small_font,
        fill=PALETTE.text_primary,
    )
    draw.text(
        (opacity_left, controls_top + 28), "OPACITY", font=small_font, fill=PALETTE.text_muted
    )
    draw.text(
        (panel_left + round(panel_width * OPACITY_VALUE_RATIO), controls_top + 28),
        "100%",
        font=small_font,
        fill=PALETTE.text_primary,
    )
    draw.text(
        (panel_left + 24, controls_top + 73),
        "Lock:   ▦   ◇   ✥   ▣",
        font=small_font,
        fill=PALETTE.text_muted,
    )


def _draw_panel_footer(
    shell: Image.Image,
    draw: ImageDraw.ImageDraw,
    panel_left: int,
    panel_right: int,
    panel_bottom: int,
    footer_icon_size: int,
    footer_y: int,
    output_size: tuple[int, int],
) -> None:
    """Stroke the footer divider and paste the footer action icons."""
    draw.line(
        (
            panel_left,
            panel_bottom - _panel_footer_height(output_size),
            panel_right,
            panel_bottom - _panel_footer_height(output_size),
        ),
        fill=PALETTE.border_default,
        width=2,
    )
    footer_icons = (
        ("icon_link.png", panel_left + 28),
        ("icon_fx.png", panel_left + 92),
        ("icon_mask.png", panel_left + 156),
        ("icon_folder.png", panel_right - 250),
        ("icon_+.png", panel_right - 172),
        ("icon_delete.png", panel_right - 94),
    )
    for icon_name, icon_x in footer_icons:
        icon = _load_icon("layers", icon_name, (footer_icon_size, footer_icon_size))
        _paste_icon(shell, icon, (icon_x, footer_y))


def _draw_static_layers_panel(
    shell: Image.Image, output_size: tuple[int, int]
) -> None:
    panel_left, panel_top, panel_right, panel_bottom = _layers_panel_bounds(output_size)
    draw = ImageDraw.Draw(shell, "RGBA")
    draw.rectangle(
        (panel_left, panel_top, panel_right, panel_bottom), fill=PALETTE.surface_base
    )
    _draw_panel_tabs(
        draw,
        panel_left,
        panel_top,
        panel_right,
        _panel_tab_height(output_size),
        scaled_font("body", output_size[0]),
        scaled_font("caption", output_size[0]),
        output_size,
    )
    footer_icon_size = icon_edge(LAYERS_FOOTER_ICON_PX, output_size)
    footer_top = panel_bottom - _panel_footer_height(output_size)
    _draw_panel_footer(
        shell,
        draw,
        panel_left,
        panel_right,
        panel_bottom,
        footer_icon_size,
        footer_top + (panel_bottom - footer_top - footer_icon_size) // 2,
        output_size,
    )


def _held_visible_range(
    layer: Mapping[str, object], total_frames: int
) -> tuple[int, int] | None:
    """Return the frames one layer shows in the panel, honouring its hold flag.

    ``held_ui_manifest`` applies this same rule when it rewrites a layer's
    ``visible_range``; reading it without copying the manifest is what keeps the
    shell cache key cheap (TECHLEAD P4).
    """
    validated_range = validate_visible_range(
        layer.get("visible_range", [0, total_frames - 1])
    )
    if validated_range is None:
        return None
    if layer.get("hold_after_animation", True) is True:
        return validated_range[0], max(total_frames - 1, validated_range[1])
    return validated_range


def _is_layer_visible(raw_range: object, frame_index: int) -> bool:
    """Return whether the frame falls inside a layer's validated visible range."""
    validated_range = validate_visible_range(raw_range)
    return (
        validated_range is not None
        and validated_range[0] <= frame_index <= validated_range[1]
    )


def _visibility_states(
    layers: Sequence[Mapping[str, object]], frame_index: int, total_frames: int
) -> tuple[bool, ...]:
    """Return each layer's panel visibility without copying the manifest."""
    return tuple(
        _is_layer_visible(_held_visible_range(layer, total_frames), frame_index)
        for layer in layers
    )


def _fit_layer_name(
    name: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, available_px: int
) -> str:
    """Shorten a layer name so the cut is visible instead of silent (A-5).

    Names reach the shell already capped at ``LAYER_NAME_MAX_CHARS`` by
    ``LayerName.display_name``, and the row never checked whether the text
    fitted, so a long name ran past the panel edge with no cue. Both limits end
    in an explicit ellipsis now.
    """
    display = name[:LAYER_NAME_MAX_CHARS]
    truncated = len(display) < len(name)
    if available_px > 0:
        while display and (
            font.getlength(display + (LAYER_NAME_ELLIPSIS if truncated else ""))
            > available_px
        ):
            display = display[:-1]
            truncated = True
    return display + (LAYER_NAME_ELLIPSIS if truncated else "")


def _paste_row_thumbnail(
    shell: Image.Image,
    layer_name: str,
    thumb_x: int,
    thumb_y: int,
    thumb_size: int,
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
) -> None:
    """Paste the layer thumbnail centered inside its white slot."""
    layer_data = layer_images.get(layer_name)
    if layer_data is None:
        return
    raw_image = layer_data[1]
    if isinstance(raw_image, Image.Image):
        thumb_target = max(1, thumb_size - 4)
        thumbnail = _get_layer_thumbnail(raw_image, thumb_target, thumb_target)
        _paste_icon(
            shell,
            thumbnail,
            (
                thumb_x + (thumb_size - thumbnail.width) // 2,
                thumb_y + (thumb_size - thumbnail.height) // 2,
            ),
        )


def _draw_layer_row(
    shell: Image.Image,
    draw: ImageDraw.ImageDraw,
    layer_name: str,
    row_rect: tuple[int, int, int, int],
    is_visible: bool,
    is_active: bool,
    thumb_size: int,
    name_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
) -> None:
    """Draw selection fill, separator, eye, thumbnail and name for one row."""
    panel_left, panel_right, row_top, row_height = row_rect
    if is_active:
        draw.rectangle(
            (panel_left, row_top, panel_right, row_top + row_height),
            fill=PALETTE.surface_selected,
        )
    draw.line(
        (panel_left, row_top + row_height, panel_right, row_top + row_height),
        fill=PALETTE.row_separator,
    )
    eye_top = row_top + (row_height - 18) // 2
    draw.ellipse(
        (panel_left + 22, eye_top, panel_left + 38, eye_top + 16),
        outline=PALETTE.text_primary if is_visible else PALETTE.text_muted,
        width=2,
    )
    thumb_x = panel_left + 72
    thumb_y = row_top + (row_height - thumb_size) // 2
    draw.rectangle(
        (thumb_x, thumb_y, thumb_x + thumb_size, thumb_y + thumb_size),
        fill=PALETTE.thumbnail_backdrop,
    )
    _paste_row_thumbnail(shell, layer_name, thumb_x, thumb_y, thumb_size, layer_images)
    text_x = thumb_x + thumb_size + 24
    draw.text(
        (text_x, row_top + (row_height - 20) // 2),
        _fit_layer_name(layer_name, name_font, panel_right - text_x - LAYERS_ROW_TEXT_TRAILING_PX),
        font=name_font,
        fill=PALETTE.text_primary if is_visible else PALETTE.text_muted,
    )


def _render_layers_rows(
    output_size: tuple[int, int],
    layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    active_id: str | None,
    vis_states: tuple[bool, ...],
) -> Image.Image:
    """Render the Layers rows band onto a transparent strip (P-2).

    The strip is composited over the cached static base, so toggling one layer
    repaints the row region instead of the header, toolbars, tabs and footer.
    """
    _, region_top, region_right, region_bottom = _layers_rows_region(output_size)
    strip = Image.new(
        "RGBA",
        (max(0, region_right), max(0, region_bottom - region_top)),
        VIEWPORT_TRANSPARENT,
    )
    if strip.width == 0 or strip.height == 0:  # pragma: no cover - degenerate size
        return strip
    panel_left, _, panel_right, panel_bottom = _layers_panel_bounds(output_size)
    row_height = _layer_row_height(output_size)
    rows_top = _layers_rows_top(output_size)
    thumb_size = _layer_row_thumbnail_size(output_size)
    name_font = scaled_font("title", output_size[0])
    draw = ImageDraw.Draw(strip, "RGBA")
    rendered_count = 0
    for index, layer in enumerate(reversed(layers)):
        row_top = rows_top + index * row_height
        if row_top >= panel_bottom - row_height:
            break
        _draw_layer_row(
            strip,
            draw,
            clean_layer_name(layer.get("name", "Layer")),
            (panel_left, panel_right, row_top - region_top, row_height),
            vis_states[len(layers) - 1 - index],
            layer.get("id") == active_id,
            thumb_size,
            name_font,
            layer_images,
        )
        rendered_count += 1

    # Overflow badge: tell the viewer rows the panel could not show (L-2).
    remaining = len(layers) - rendered_count
    if remaining > 0:
        overflow_y = rows_top + rendered_count * row_height
        if overflow_y < panel_bottom - 20:
            draw.text(
                (panel_left + LAYERS_OVERFLOW_INSET_PX, overflow_y - region_top + 4),
                f"+{remaining} more layer{'s' if remaining != 1 else ''}",
                font=scaled_font("caption", output_size[0]),
                fill=PALETTE.text_muted,
            )
    return strip


def held_ui_manifest(
    layers: Sequence[Mapping[str, object]], total_frames: int
) -> tuple[dict[str, object], ...]:
    """Keep completed animation layers visible in the Photoshop Layers panel."""
    held: list[dict[str, object]] = []
    for layer in layers:
        copy = dict(layer)
        if copy.get("hold_after_animation", True) is True:
            validated_range = validate_visible_range(
                copy.get("visible_range", [0, total_frames - 1])
            )
            if validated_range is not None:
                copy["visible_range"] = [
                    validated_range[0],
                    max(total_frames - 1, validated_range[1]),
                ]
        held.append(copy)
    return tuple(held)


def active_layer_id(
    layers: Sequence[Mapping[str, object]], frame_index: int
) -> str | None:
    """Return the active animated layer for Photoshop panel highlighting."""
    active: str | None = None
    for layer in layers:
        if not is_layer_active_at_frame(layer, frame_index):
            continue
        active = str(layer.get("id", "")) or active
    return active


def _fit_document_into_viewport(
    document: Image.Image, viewport_size: tuple[int, int, int, int]
) -> tuple[Image.Image, tuple[int, int]]:
    """Scale the document to overfill the viewport and center it inside."""
    left, top, right, bottom = viewport_size
    target_width = right - left
    target_height = bottom - top
    document_scale = (
        min(target_width / document.width, target_height / document.height)
        * DOCUMENT_FILL_SCALE
    )
    resized = document.resize(
        (
            max(1, round(document.width * document_scale)),
            max(1, round(document.height * document_scale)),
        ),
        Image.Resampling.LANCZOS,
    )
    return resized, (
        left + (target_width - resized.width) // 2,
        top + (target_height - resized.height) // 2,
    )


_static_shell_cache: OrderedDict[tuple[int, int], Image.Image] = OrderedDict()

_ROWS_CACHE: OrderedDict[
    tuple[
        tuple[int, int],
        str | None,
        tuple[bool, ...],
        tuple[tuple[str, str], ...],
    ],
    Image.Image,
] = OrderedDict()


def _get_static_shell_base(output_size: tuple[int, int]) -> Image.Image:
    """Return the frame-invariant shell for one output size as a fresh copy.

    The header, both toolbars, the tab strip, the controls row and the footer
    depend on nothing but the output size, so they are built once per size and
    every frame composites its rows onto a copy of that base (P-2).
    """
    cache_key = (output_size[0], output_size[1])
    cached = lru_lookup(_static_shell_cache, cache_key)
    if cached is not None:
        return cached.copy()

    shell = Image.new("RGBA", output_size, VIEWPORT_TRANSPARENT)
    _draw_native_header(shell, output_size)
    _draw_narrow_toolbars(shell, output_size)
    _draw_static_layers_panel(shell, output_size)
    lru_store(_static_shell_cache, cache_key, shell, STATIC_SHELL_CACHE_LIMIT)
    return shell.copy()


def _panel_content_stamp(
    layers: Sequence[Mapping[str, object]],
) -> tuple[tuple[str, str], ...]:
    """Identify the panel's content so another PSD cannot reuse a cached strip.

    A visibility tuple alone is not enough to key a cached row strip: two renders
    can share one visibility pattern. Layer id plus display name is what the rows
    are drawn from, so that is what the key carries.
    """
    return tuple(
        (str(layer.get("id", "")), clean_layer_name(layer.get("name", "Layer")))
        for layer in layers
    )


def prepare_photoshop_ui_shell(
    layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    frame_index: int,
    output_size: tuple[int, int],
    document_rect: tuple[int, int, int, int],
    total_frames: int,
) -> Image.Image:
    """Render the Photoshop shell with its document viewport transparent.

    ``document_rect`` stays on the signature because the caller owns the
    viewport, but the shell never paints it, so it is out of the cache key: a
    viewport that moves between frames must not rebuild an invariant shell.
    """
    del document_rect
    active_id = active_layer_id(layers, frame_index)
    vis_states = _visibility_states(layers, frame_index, total_frames)
    cache_key = (output_size, active_id, vis_states, _panel_content_stamp(layers))
    rows = lru_lookup(_ROWS_CACHE, cache_key)
    if rows is None:
        held = held_ui_manifest(layers, total_frames)
        rows = _render_layers_rows(output_size, held, layer_images, active_id, vis_states)
        lru_store(_ROWS_CACHE, cache_key, rows, DYNAMIC_SHELL_CACHE_LIMIT)
    shell = _get_static_shell_base(output_size)
    shell.alpha_composite(rows, dest=(0, _layers_rows_region(output_size)[1]))
    return shell


def _compose_photoshop_ui_frame(
    document: Image.Image,
    output_size: tuple[int, int],
    layers: Sequence[Mapping[str, object]] | None = None,
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]] | None = None,
    frame_index: int = 0,
    active_id: str | None = None,
) -> Image.Image:
    """Place a composed PSD document inside a narrow, PSD-aware Photoshop shell."""
    if document.mode != "RGBA":
        document = document.convert("RGBA")
    validate_positive_size(output_size, "Photoshop UI output size must be positive")
    shell = Image.new("RGBA", output_size, PALETTE.surface_base)
    _draw_native_header(shell, output_size)
    _draw_narrow_toolbars(shell, output_size)
    document_rect = photoshop_document_rect(output_size)
    ImageDraw.Draw(shell, "RGBA").rectangle(document_rect, fill=PALETTE.viewport_backdrop)
    resized, destination = _fit_document_into_viewport(document, document_rect)
    shell.alpha_composite(resized, dest=destination)
    held = held_ui_manifest(layers or (), frame_index + 1)
    shell.alpha_composite(
        _render_layers_rows(
            output_size,
            held,
            layer_images or {},
            active_id,
            _visibility_states(held, frame_index, frame_index + 1),
        ),
        dest=(0, _layers_rows_region(output_size)[1]),
    )
    return shell


def photoshop_safe_area_geometry(
    output_size: tuple[int, int],
) -> dict[str, tuple[int, int, int, int]]:
    """Return runtime Photoshop shell regions for safe-area diagnostics."""
    validate_positive_size(output_size, "Photoshop UI output size must be positive")
    width, height = output_size
    header_height = max(64, round(width * 0.074))
    workspace_top = round(WORKSPACE_TOP * height / REFERENCE_SIZE[1])
    _, panel_top, _, panel_bottom = _layers_panel_bounds(output_size)
    left_toolbar_right = round(LEFT_TOOLBAR_RIGHT * width / REFERENCE_SIZE[0])
    right_toolbar_left = round(RIGHT_TOOLBAR_LEFT * width / REFERENCE_SIZE[0])
    document_left, document_top, document_right, document_bottom = (
        photoshop_document_rect(output_size)
    )
    document_margin = max(12, round(width * 0.012))
    return {
        "output": (0, 0, width, height),
        "header": (0, 0, width, header_height),
        "workspace": (0, workspace_top, width, panel_top),
        "left_toolbar": (0, workspace_top, left_toolbar_right, panel_top),
        "right_toolbar": (right_toolbar_left, workspace_top, width, panel_top),
        "document_viewport": (
            document_left,
            document_top,
            document_right,
            document_bottom,
        ),
        "document_safe": (
            document_left + document_margin,
            document_top + document_margin,
            document_right - document_margin,
            document_bottom - document_margin,
        ),
        "layers_panel": (0, panel_top, width, panel_bottom),
    }


__all__ = [
    "active_layer_id",
    "held_ui_manifest",
    "icon_edge",
    "photoshop_document_rect",
    "photoshop_safe_area_geometry",
    "prepare_photoshop_ui_shell",
    "scaled_font",
    "uniform_scale",
]
