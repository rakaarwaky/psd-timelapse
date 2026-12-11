"""Stateless pixel masking and brush reveal utility functions for Compositor."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Mapping, Sequence

import numpy as np
from PIL import Image, ImageDraw

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
    select_keyframe_at_frame,
    validate_visible_range,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    REVEAL_AXIS_X,
    REVEAL_AXIS_Y,
    SILHOUETTE_CACHE_LIMIT,
    SILHOUETTE_CACHE_MAX_BYTES,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    RootLayerRecord,
    as_float,
)

# Caller-owned cache of extracted silhouette alphas. The value keeps a reference
# to the source image alongside the alpha: an ``id()`` key is only stable while
# the object it names is alive, so pinning the source is what stops a freed
# silhouette's id being reused by a different image and serving stale pixels.
SilhouetteAlphaCache = OrderedDict[int, tuple[Image.Image, Image.Image]]


def _get_keyframes_from_layer(
    animator_layer: object, key: str
) -> Sequence[object] | None:
    """Extract a valid keyframe sequence from an animator layer."""
    if not isinstance(animator_layer, Mapping):
        return None
    raw_keyframes = animator_layer.get(key, [])
    if not isinstance(raw_keyframes, Sequence) or isinstance(
        raw_keyframes, (str, bytes)
    ):
        return None
    return raw_keyframes


def manifest_brush_progress(animator_layer: object, frame_index: int) -> float:
    """Return the active brush pressure/progress at a frame."""
    raw_keyframes = _get_keyframes_from_layer(animator_layer, "brush_keyframes")
    if not raw_keyframes:
        return 1.0
    selected = select_keyframe_at_frame(raw_keyframes, frame_index)
    if selected is None:
        return 0.0
    return min(
        max(as_float(selected.get("pressure", selected.get("progress")), 0.0), 0.0), 1.0
    )


def manifest_clip_progress(
    manifest_layer: Mapping[str, object], frame_index: int, fps: float = 30.0
) -> float:
    """Return post-reveal silhouette clip progress for a manifest layer."""
    visible_range = manifest_layer.get("visible_range", [0, 0])
    validated = validate_visible_range(visible_range)
    if validated is None:
        return 1.0
    start_frame, end_frame = validated
    clip_duration = as_float(manifest_layer.get("clip_duration"), 0.0)
    if clip_duration <= 0.0:
        return 1.0
    clip_frames = round(clip_duration * fps)
    reveal_end_frame = end_frame - clip_frames
    if frame_index < max(start_frame, reveal_end_frame):
        return 0.0
    if frame_index >= end_frame:
        return 1.0
    return (frame_index - reveal_end_frame) / max(clip_frames, 1)


def _reveal_axis(direction: str) -> str:
    """Return the frontier axis for a brush source direction."""
    return REVEAL_AXIS_Y if direction in {"top", "bottom"} else REVEAL_AXIS_X


def _axis_spans(width: int, height: int, axis: str) -> tuple[int, int]:
    """Return the (frontier_span, cross_span) pair for a reveal axis."""
    return (height, width) if axis == REVEAL_AXIS_Y else (width, height)


def _compute_soft_edge_offset(frontier: int, step: int, forward: bool) -> int:
    """Return the pixel offset for one soft-edge step."""
    return frontier + step if forward else frontier - step


def _soft_edge_line(
    draw: ImageDraw.ImageDraw,
    offset: int,
    alpha: int,
    cross: int,
    axis: str,
) -> None:
    """Draw a single soft-edge line at offset along axis."""
    if axis == REVEAL_AXIS_Y:
        draw.line([(0, offset), (cross, offset)], fill=alpha)
    else:
        draw.line([(offset, 0), (offset, cross)], fill=alpha)


def _soft_edge(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    frontier: int,
    radius: int,
    forward: bool,
    axis: str,
) -> None:
    """Fade the brush frontier over radius pixels along axis."""
    span, cross = _axis_spans(width, height, axis)
    for step in range(radius):
        alpha = int(255 * (1.0 - step / radius))
        offset = _compute_soft_edge_offset(frontier, step, forward)
        if 0 <= offset < span:
            _soft_edge_line(draw, offset, alpha, cross, axis)


def _reveal_rectangle(
    span: int,
    cross: int,
    frontier: int,
    forward: bool,
    axis: str,
) -> tuple[int, int, int, int]:
    """Return the filled reveal rectangle for one axis direction."""
    start = 0 if forward else span - frontier
    end = frontier if forward else span
    return (0, start, cross, end) if axis == REVEAL_AXIS_Y else (start, 0, end, cross)


def _draw_reveal(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    progress: float,
    edge_radius: int,
    forward: bool,
    axis: str,
) -> None:
    """Draw a directional brush reveal along axis with a soft edge.

    A progress clamped to 1.0 fills the whole span so the frontier-copied
    alpha path renders a full reveal: this keeps ``progress >= 1.0``
    contiguous with the last frontier frame instead of snapping to the raw
    image (the 1-frame completion pop at a shot's hold region).
    """
    clamped = min(max(progress, 0.0), 1.0)
    span, cross = _axis_spans(width, height, axis)
    frontier = int(span * clamped)
    if clamped >= 1.0:
        # Full reveal: fill the entire span, no soft edge to draw.
        draw.rectangle(_reveal_rectangle(span, cross, span, forward, axis), fill=255)
        return
    draw.rectangle(_reveal_rectangle(span, cross, frontier, forward, axis), fill=255)
    soft_frontier = frontier if forward else span - frontier
    _soft_edge(draw, width, height, soft_frontier, edge_radius, forward, axis)


def apply_brush_reveal(
    image: Image.Image,
    progress: float,
    motion: str,
    source_direction: str,
    edge_radius_px: float = 16.0,
    brush_size: float | None = None,
) -> Image.Image:
    """Apply a directional soft-edged reveal alpha mask to a layer image."""
    del motion
    if progress <= 0.0:
        return Image.new("RGBA", image.size, (0, 0, 0, 0))
    width, height = image.size
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    axis = _reveal_axis(source_direction)
    forward = source_direction in {"top", "left"}
    radius = (
        max(1, int(brush_size))
        if brush_size is not None
        else max(1, int(edge_radius_px))
    )
    _draw_reveal(draw, width, height, progress, radius, forward, axis)

    curr_alpha = np.asarray(image.getchannel("A"), dtype=np.float32)
    reveal_alpha = np.asarray(mask, dtype=np.float32)
    combined = (curr_alpha * reveal_alpha / 255.0).astype(np.uint8)
    revealed = image.copy()
    revealed.putalpha(Image.fromarray(combined, mode="L"))
    return revealed


def _build_wipe_mask(
    width: int, height: int, progress: float, direction: str
) -> np.ndarray:
    """Build a binary mask for the silhouette wipe transition."""
    mask = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(mask)
    if direction in {"left", "right"}:
        wipe_width = int(width * progress)
        if direction == "left":
            draw.rectangle((0, 0, wipe_width, height), fill=0)
        else:
            draw.rectangle((width - wipe_width, 0, width, height), fill=0)
    else:
        wipe_height = int(height * progress)
        if direction == "top":
            draw.rectangle((0, 0, width, wipe_height), fill=0)
        else:
            draw.rectangle((0, height - wipe_height, width, height), fill=0)
    return np.asarray(mask, dtype=np.float32) / 255.0


def _paste_silhouette_piece(
    sil_mask: Image.Image,
    sil_full_alpha: Image.Image,
    crop_left: int,
    crop_top: int,
) -> None:
    """Paste the intersecting silhouette region onto the mask."""
    sil_w, sil_h = sil_full_alpha.size
    intersect_left = max(0, crop_left)
    intersect_top = max(0, crop_top)
    intersect_right = min(sil_w, crop_left + sil_mask.width)
    intersect_bottom = min(sil_h, crop_top + sil_mask.height)
    if intersect_right > intersect_left and intersect_bottom > intersect_top:
        piece = sil_full_alpha.crop(
            (intersect_left, intersect_top, intersect_right, intersect_bottom)
        )
        sil_mask.paste(piece, (intersect_left - crop_left, intersect_top - crop_top))


def _build_silhouette_mask(
    width: int,
    height: int,
    destination: tuple[int, int],
    silhouette_bbox: tuple[int, int, int, int],
    sil_full_alpha: Image.Image,
) -> Image.Image:
    """Crop the silhouette alpha to the destination region."""
    sil_mask = Image.new("L", (width, height), 0)
    crop_left = destination[0] - silhouette_bbox[0]
    crop_top = destination[1] - silhouette_bbox[1]
    _paste_silhouette_piece(sil_mask, sil_full_alpha, crop_left, crop_top)
    return sil_mask


def _blend_alpha_with_wipe(
    curr_alpha: np.ndarray,
    clipped_alpha: np.ndarray,
    wipe_factor: np.ndarray | None,
) -> np.ndarray:
    """Blend current alpha with clipped alpha using optional wipe factor."""
    if wipe_factor is None:
        return clipped_alpha.astype(np.uint8)
    return (curr_alpha * wipe_factor + clipped_alpha * (1.0 - wipe_factor)).astype(
        np.uint8
    )


def _unwrap_silhouette_payload(payload: object) -> object:
    """Return the Pillow image behind a silhouette payload, unwrapping records.

    An extracted silhouette arrives as a :class:`RootLayerRecord`; every other
    payload (a bare image from a test) is handed through untouched.
    """
    if isinstance(payload, RootLayerRecord):
        return payload.image
    return payload


def _get_cached_silhouette_alpha(
    cache: SilhouetteAlphaCache, silhouette_image: Image.Image
) -> Image.Image:
    """Lookup or extract and cache the full silhouette alpha channel."""
    key = id(silhouette_image)
    cached = lru_lookup(cache, key)
    if cached is not None:
        return cached[1]
    alpha = silhouette_image.getchannel("A")
    lru_store_bounded(
        cache,
        key,
        (silhouette_image, alpha),
        SILHOUETTE_CACHE_LIMIT,
        SILHOUETTE_CACHE_MAX_BYTES,
        lambda pinned: raster_bytes(pinned[0]) + raster_bytes(pinned[1]),
    )
    return alpha


def _compose_silhouette_alpha(
    image: Image.Image,
    destination: tuple[int, int],
    silhouette_bbox: tuple[int, int, int, int],
    sil_full_alpha: Image.Image,
    wipe_factor: np.ndarray | None,
) -> Image.Image:
    """Compose the silhouette-masked alpha onto the image."""
    width, height = image.size
    sil_mask = _build_silhouette_mask(
        width, height, destination, silhouette_bbox, sil_full_alpha
    )
    curr_alpha = np.asarray(image.getchannel("A"), dtype=np.float32)
    clipped_alpha = np.minimum(curr_alpha, np.asarray(sil_mask, dtype=np.float32))
    rendered = image.copy()
    rendered.putalpha(
        Image.fromarray(
            _blend_alpha_with_wipe(curr_alpha, clipped_alpha, wipe_factor), mode="L"
        )
    )
    return rendered


def clip_brush_to_silhouette(
    image: Image.Image,
    destination: tuple[int, int],
    silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
    clip_progress: float,
    motion: str,
    source_direction: str,
    silhouette_cache: SilhouetteAlphaCache,
) -> Image.Image:
    """Clip an animated layer against a static silhouette during its hold phase.

    ``silhouette_cache`` is the caller's: a utility holds no state across calls,
    so the repeated alpha extraction a silhouette clip needs is owned by the
    capability that renders a whole frame sequence.
    """
    del motion
    if clip_progress <= 0.0 or silhouette_layer is None:
        return image
    silhouette_bbox, silhouette_image = silhouette_layer
    # An extracted silhouette arrives wrapped in a RootLayerRecord; unwrap it
    # before the isinstance gate so the clip still applies (review/3 BE-004).
    silhouette_image = _unwrap_silhouette_payload(silhouette_image)
    if not isinstance(silhouette_image, Image.Image):
        return image
    width, height = image.size
    wipe_factor = None
    clamped_progress = min(1.0, max(0.0, clip_progress))
    if clamped_progress < 1.0:
        wipe_factor = _build_wipe_mask(
            width, height, clamped_progress, source_direction
        )

    sil_full_alpha = _get_cached_silhouette_alpha(silhouette_cache, silhouette_image)
    return _compose_silhouette_alpha(
        image, destination, silhouette_bbox, sil_full_alpha, wipe_factor
    )


__all__ = [
    "SilhouetteAlphaCache",
    "apply_brush_reveal",
    "clip_brush_to_silhouette",
    "manifest_brush_progress",
    "manifest_clip_progress",
]
