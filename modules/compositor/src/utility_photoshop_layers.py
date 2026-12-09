"""Photoshop shell Layers panel: manifest state, row content and the rows strip.

The strip is the one part of the shell a visibility change repaints, so this
module also owns the manifest reading the rows cache key is built from. Like
every utility it holds no state: the thumbnail cache is passed in by the
capability that renders the frames.
"""

from collections import OrderedDict
from collections.abc import Mapping, Sequence

from PIL import Image, ImageDraw, ImageFont

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    is_layer_active_at_frame,
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
    validate_visible_range,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    LAYER_NAME_ELLIPSIS,
    LAYER_NAME_MAX_CHARS,
    LAYERS_OVERFLOW_INSET_PX,
    LAYERS_ROW_TEXT_TRAILING_PX,
    THUMBNAIL_CACHE_LIMIT,
    THUMBNAIL_CACHE_MAX_BYTES,
    VIEWPORT_TRANSPARENT,
    PhotoshopShellLayout,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    PHOTOSHOP_UI_PALETTE as PALETTE,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    clean_layer_name,
)

# Thumbnail of one layer at one edge, keyed by the source's ``id()``. The value
# pins the source image, because CPython reuses the address of a freed object:
# holding the source is what makes an id hit provable to be *this* layer.
LayerThumbnailCache = OrderedDict[tuple[int, int, int], tuple[Image.Image, Image.Image]]


def _pinned_thumbnail_bytes(pinned: tuple[Image.Image, Image.Image]) -> int:
    """Return one entry's cost: the pinned full-size source plus its thumbnail."""
    return raster_bytes(pinned[0]) + raster_bytes(pinned[1])


def _get_layer_thumbnail(
    cache: LayerThumbnailCache, raw_image: Image.Image, thumb_w: int, thumb_h: int
) -> Image.Image:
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
    cached = lru_lookup(cache, cache_key)
    if cached is not None:
        source, thumbnail = cached
        if source is raw_image:
            return thumbnail
        cache.pop(cache_key, None)
    thumbnail = raw_image.convert("RGBA").resize(
        (thumb_w, thumb_h), Image.Resampling.BILINEAR
    )
    lru_store_bounded(
        cache,
        cache_key,
        (raw_image, thumbnail),
        THUMBNAIL_CACHE_LIMIT,
        THUMBNAIL_CACHE_MAX_BYTES,
        _pinned_thumbnail_bytes,
    )
    return thumbnail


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


def visibility_states(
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

    This row is the only applier of the cap: names arrive at full length from
    the manifest, get capped at ``LAYER_NAME_MAX_CHARS``, then cut further until
    the text fits the row width. Both limits end in an explicit ellipsis.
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


def _unwrap_thumbnail_image(payload: object) -> object:
    """Return the Pillow image behind a thumbnail payload, unwrapping records."""
    return payload.image if hasattr(payload, "image") else payload


def _paste_row_thumbnail(
    shell: Image.Image,
    cache: LayerThumbnailCache,
    layer_id: str,
    thumb_x: int,
    thumb_y: int,
    thumb_size: int,
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
) -> None:
    """Paste the layer thumbnail centered inside its white slot."""
    layer_data = layer_images.get(layer_id)
    if layer_data is None:
        return
    raw_image = _unwrap_thumbnail_image(layer_data[1])
    if isinstance(raw_image, Image.Image):
        thumb_target = max(1, thumb_size - 4)
        thumbnail = _get_layer_thumbnail(cache, raw_image, thumb_target, thumb_target)
        shell.alpha_composite(
            thumbnail,
            dest=(
                thumb_x + (thumb_size - thumbnail.width) // 2,
                thumb_y + (thumb_size - thumbnail.height) // 2,
            ),
        )


def _draw_layer_row(
    shell: Image.Image,
    draw: ImageDraw.ImageDraw,
    cache: LayerThumbnailCache,
    layer_id: str,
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
    _paste_row_thumbnail(
        shell, cache, layer_id, thumb_x, thumb_y, thumb_size, layer_images
    )
    text_x = thumb_x + thumb_size + 24
    draw.text(
        (text_x, row_top + (row_height - 20) // 2),
        _fit_layer_name(
            layer_name, name_font, panel_right - text_x - LAYERS_ROW_TEXT_TRAILING_PX
        ),
        font=name_font,
        fill=PALETTE.text_primary if is_visible else PALETTE.text_muted,
    )


def render_layers_rows(
    layout: PhotoshopShellLayout,
    layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    active_id: str | None,
    vis_states: tuple[bool, ...],
    cache: LayerThumbnailCache,
    name_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    badge_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> Image.Image:
    """Render the Layers rows band onto a transparent strip (P-2).

    The strip is composited over the cached static base, so toggling one layer
    repaints the row region instead of the header, toolbars, tabs and footer.
    """
    _, region_top, region_right, region_bottom = layout.rows_region
    strip = Image.new(
        "RGBA",
        (max(0, region_right), max(0, region_bottom - region_top)),
        VIEWPORT_TRANSPARENT,
    )
    if strip.width == 0 or strip.height == 0:
        return strip
    panel_left, _, panel_right, panel_bottom = layout.panel_bounds
    row_height = layout.row_height
    rows_top = layout.rows_top
    thumb_size = layout.row_thumbnail_px
    draw = ImageDraw.Draw(strip, "RGBA")
    rendered_count = 0
    for index, layer in enumerate(reversed(layers)):
        row_top = rows_top + index * row_height
        if row_top >= panel_bottom - row_height:
            break
        _draw_layer_row(
            strip,
            draw,
            cache,
            str(layer.get("id", "")),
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
                font=badge_font,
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


def panel_content_stamp(
    layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]] | None = None,
) -> tuple[tuple[str, str] | int, ...]:
    """Identify the panel's content so another PSD cannot reuse a cached strip.

    A visibility tuple alone is not enough to key a cached row strip: two
    renders can share one visibility pattern. Each row carries the layer id
    plus display name, and — when the source images are available — the
    thumbnail identity the rows actually composite, so two documents that
    share ids, names and visibility but differ in artwork key separately
    (review/3 BE-006).
    """
    stamp: list[tuple[str, str] | int] = []
    for layer in layers:
        layer_id = str(layer.get("id", ""))
        name = clean_layer_name(layer.get("name", "Layer"))
        if layer_images is not None:
            record = layer_images.get(layer_id)
            if record is not None:
                payload = record[1]
                image = payload.image if hasattr(payload, "image") else payload
                if isinstance(image, Image.Image):
                    # id() is the same source pin the thumbnail cache already
                    # uses: a different source document yields a different
                    # thumbnail object and therefore a different key.
                    stamp.append(id(image))
                    continue
        stamp.append((layer_id, name))
    return tuple(stamp)


__all__ = [
    "LayerThumbnailCache",
    "active_layer_id",
    "held_ui_manifest",
    "panel_content_stamp",
    "render_layers_rows",
    "visibility_states",
]
