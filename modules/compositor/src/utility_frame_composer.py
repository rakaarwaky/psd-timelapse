"""Stateless frame-composition helpers for Compositor capabilities."""

from collections import OrderedDict
from collections.abc import Mapping, Sequence

from PIL import Image, ImageDraw


def as_float(value: object, default: float = 0.0) -> float:
    """Convert a value to float, returning a deterministic default on failure."""
    if isinstance(value, (int, float)):
        return float(value)
    return default


def find_silhouette_layer(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
) -> tuple[tuple[int, int, int, int], object] | None:
    """Find the first static manifest layer that has a rendered image."""
    for layer in manifest_layers:
        if str(layer.get("animation_type", "none")).lower() != "none":
            continue
        name = str(layer.get("name", "")).split("\x00", 1)[0]
        if name in layer_images:
            return layer_images[name]
    return None


def manifest_motion_keyframe(
    animator_layer: object, frame_index: int
) -> Mapping[str, object] | None:
    """Select the latest Animator motion keyframe at a frame."""
    if not isinstance(animator_layer, Mapping):
        return None
    raw_keyframes = animator_layer.get("motion_keyframes", [])
    if not isinstance(raw_keyframes, Sequence) or isinstance(
        raw_keyframes, (str, bytes)
    ):
        return None
    selected: Mapping[str, object] | None = None
    for keyframe in raw_keyframes:
        if not isinstance(keyframe, Mapping):
            continue
        if int(as_float(keyframe.get("frame"), 0.0)) <= frame_index:
            selected = keyframe
        else:
            break
    return selected


def manifest_brush_progress(animator_layer: object, frame_index: int) -> float:
    """Return the active brush pressure/progress at a frame."""
    if not isinstance(animator_layer, Mapping):
        return 1.0
    raw_keyframes = animator_layer.get("brush_keyframes", [])
    if not isinstance(raw_keyframes, Sequence) or not raw_keyframes:
        return 1.0
    selected: Mapping[str, object] | None = None
    for keyframe in raw_keyframes:
        if not isinstance(keyframe, Mapping):
            continue
        if int(as_float(keyframe.get("frame"), 0.0)) <= frame_index:
            selected = keyframe
        else:
            break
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
    if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
        return 1.0
    start_frame, end_frame = int(visible_range[0]), int(visible_range[1])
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


def apply_brush_reveal(
    image: Image.Image,
    progress: float,
    motion: str,
    source_direction: str,
    brush_size: float,
) -> Image.Image:
    """Apply a directional soft-edge brush reveal to a brush-animated image.

    ``progress`` drives the reveal frontier; ``brush_size`` sets the
    soft-edge radius at the frontier (FR-003 brush semantics).
    """
    del motion
    if progress >= 1.0:
        return image
    if progress <= 0.0:
        return Image.new("RGBA", image.size, (0, 0, 0, 0))
    mask = Image.new("L", image.size, 0)
    draw = ImageDraw.Draw(mask)
    width, height = image.size
    direction = source_direction.lower()
    edge_radius = max(int(brush_size), 1)
    if direction in {"top", "bottom"}:
        reveal_height = int(height * progress)
        if direction == "top":
            draw.rectangle((0, 0, width, reveal_height), fill=255)
            _soft_edge_horizontal(draw, width, height, reveal_height, edge_radius, True)
        else:
            draw.rectangle(
                (0, height - reveal_height, width, height), fill=255
            )
            _soft_edge_horizontal(
                draw, width, height, height - reveal_height, edge_radius, False
            )
    else:
        reveal_width = int(width * progress)
        if direction == "right":
            draw.rectangle((width - reveal_width, 0, width, height), fill=255)
            _soft_edge_vertical(
                draw, width, height, width - reveal_width, edge_radius, False
            )
        else:
            draw.rectangle((0, 0, reveal_width, height), fill=255)
            _soft_edge_vertical(draw, width, height, reveal_width, edge_radius, True)
    rendered = image.copy()
    rendered.putalpha(mask)
    return rendered


_SILHOUETTE_CACHE_LIMIT = 32
_silhouette_alpha_cache: OrderedDict[
    tuple[tuple[int, int], tuple[int, int]], Image.Image
] = OrderedDict()


def _get_cached_silhouette_alpha(
    silhouette_image: Image.Image, target_size: tuple[int, int]
) -> Image.Image:
    # Keyed by geometry: one silhouette per run shares this cache safely.
    key = (silhouette_image.size, target_size)
    if key in _silhouette_alpha_cache:
        _silhouette_alpha_cache.move_to_end(key)
        return _silhouette_alpha_cache[key]
    alpha = (
        silhouette_image.convert("RGBA")
        .getchannel("A")
        .resize(target_size, Image.Resampling.LANCZOS)
    )
    _silhouette_alpha_cache[key] = alpha
    _silhouette_alpha_cache.move_to_end(key)
    while len(_silhouette_alpha_cache) > _SILHOUETTE_CACHE_LIMIT:
        _silhouette_alpha_cache.popitem(last=False)
    return alpha


def clip_brush_to_silhouette(
    image: Image.Image,
    destination: tuple[int, int],
    silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
    clip_progress: float,
    motion: str,
    source_direction: str,
) -> Image.Image:
    """Clip an animated layer against a static silhouette during its hold phase."""
    del destination, motion
    if clip_progress >= 1.0 or silhouette_layer is None:
        return image
    _, silhouette_image = silhouette_layer
    if not isinstance(silhouette_image, Image.Image):
        return image
    width, height = image.size
    mask = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(mask)
    direction = source_direction.lower()
    if direction in {"left", "right"}:
        wipe_width = int(width * clip_progress)
        if direction == "left":
            draw.rectangle((0, 0, width - wipe_width, height), fill=0)
        else:
            draw.rectangle((wipe_width, 0, width, height), fill=0)
    else:
        wipe_height = int(height * clip_progress)
        if direction == "top":
            draw.rectangle((0, 0, width, height - wipe_height), fill=0)
        else:
            draw.rectangle((0, wipe_height, width, height), fill=0)
    silhouette_alpha = _get_cached_silhouette_alpha(silhouette_image, image.size)
    import numpy as np

    mask_arr = np.minimum(np.asarray(mask), np.asarray(silhouette_alpha))
    rendered = image.copy()
    rendered.putalpha(Image.fromarray(mask_arr.astype(np.uint8)))
    return rendered


def active_camera_layer_index(
    manifest_layers: Sequence[Mapping[str, object]], frame_index: int
) -> int | None:
    """Return the first animated layer active at a frame."""
    for index, layer in enumerate(manifest_layers):
        if str(layer.get("animation_type", "none")).lower() not in {"brush", "drag"}:
            continue
        visible_range = layer.get("visible_range", [0, 0])
        if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
            continue
        start_frame, end_frame = int(visible_range[0]), int(visible_range[1])
        if start_frame <= frame_index <= end_frame:
            return index
    return None


def camera_target_for_layer(
    manifest_layer: Mapping[str, object],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    animator_layers: Mapping[str, object],
    frame_index: int,
    scene_size: tuple[int, int],
) -> tuple[float, float, float]:
    """Compute a camera target from native layer geometry and active motion."""
    name = str(manifest_layer.get("name", "")).split("\x00", 1)[0]
    layer_data = layer_images.get(name)
    if layer_data is None:
        return scene_size[0] / 2.0, scene_size[1] / 2.0, 1.0
    bounds, _ = layer_data
    center_x = (bounds[0] + bounds[2]) / 2.0
    center_y = (bounds[1] + bounds[3]) / 2.0
    animator_layer = animator_layers.get(str(manifest_layer.get("id", name)), {})
    keyframe = manifest_motion_keyframe(animator_layer, frame_index)
    if keyframe:
        center_x = as_float(keyframe.get("x"), center_x)
        center_y = as_float(keyframe.get("y"), center_y)
    return center_x, center_y, 1.05




def _soft_edge_horizontal(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    y_frontier: int,
    radius: int,
    forward: bool,
) -> None:
    """Fade the brush frontier along X over ``radius`` pixels."""
    for step in range(radius):
        alpha = int(255 * (1.0 - step / radius))
        y = y_frontier + step if forward else y_frontier - step
        if 0 <= y < height:
            draw.line([(0, y), (width, y)], fill=alpha)


def _soft_edge_vertical(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    x_frontier: int,
    radius: int,
    forward: bool,
) -> None:
    """Fade the brush frontier along Y over ``radius`` pixels."""
    for step in range(radius):
        alpha = int(255 * (1.0 - step / radius))
        x = x_frontier + step if forward else x_frontier - step
        if 0 <= x < width:
            draw.line([(x, 0), (x, height)], fill=alpha)


__all__ = [
    "active_camera_layer_index",
    "apply_brush_reveal",
    "as_float",
    "camera_target_for_layer",
    "clip_brush_to_silhouette",
    "find_silhouette_layer",
    "manifest_brush_progress",
    "manifest_clip_progress",
    "manifest_motion_keyframe",
]
