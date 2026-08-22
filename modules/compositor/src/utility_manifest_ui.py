"""Stateless manifest UI drawing helpers."""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from modules.shared.src.common.taxonomy_common_constant import (
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    CANVAS_CENTER_X,
    CANVAS_CENTER_Y,
)

_BRUSH_OBJECT_RADIUS_SCALE = 0.28
_BRUSH_MIN_RADIUS = 8.0
_MOUSE_POINTER_SIZE = 96


def apply_manifest_ui(
    canvas: object,
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
    animator_layers: Mapping[str, object],
    frame_index: int,
    as_float: Callable[..., float],
    motion_keyframe: Callable[[object, int], Mapping[str, object]],
    brush_progress: Callable[[object, int], float],
) -> object:
    """Draw the active brush ring or mouse pointer above PSD artwork."""
    from PIL import Image

    if not isinstance(canvas, Image.Image):
        raise TypeError("Manifest UI requires a Pillow canvas")
    for manifest_layer in manifest_layers:
        animation_type = str(manifest_layer.get("animation_type", "")).lower()
        if animation_type not in {"brush", "drag"}:
            continue
        clip_duration = as_float(manifest_layer.get("clip_duration"), default=0.0)
        if clip_duration <= 0.0:
            continue
        visible_range = manifest_layer.get("visible_range", [0, 0])
        if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
            raise ValueError("Animated UI layer visible_range must contain two values")
        start_frame, end_frame = int(visible_range[0]), int(visible_range[1])
        clip_frame_count = round(clip_duration * 30)
        reveal_end_frame = end_frame - clip_frame_count
        if frame_index < start_frame or frame_index > reveal_end_frame:
            continue
        layer_name = str(manifest_layer.get("name", "")).split("\\x00", 1)[0]
        layer_data = layer_images.get(layer_name)
        if layer_data is None:
            continue
        bbox, raw_image = layer_data
        if not isinstance(raw_image, Image.Image):
            continue
        animator_layer = animator_layers.get(str(manifest_layer.get("id", layer_name)))
        keyframe = motion_keyframe(animator_layer, frame_index)
        offset_x = as_float(keyframe.get("x"), default=CANVAS_CENTER_X)
        offset_y = as_float(keyframe.get("y"), default=CANVAS_CENTER_Y)
        destination = (
            int(bbox[0] + round(offset_x - CANVAS_CENTER_X)),
            int(bbox[1] + round(offset_y - CANVAS_CENTER_Y)),
        )
        if animation_type == "brush":
            progress = brush_progress(animator_layer, frame_index)
            position = brush_cursor_position(
                destination,
                raw_image.size,
                progress,
                str(manifest_layer.get("source_direction", "")),
                str(manifest_layer.get("motion", "")),
            )
            brush_size = manifest_brush_size(animator_layer, frame_index, as_float)
            radius = brush_cursor_radius(raw_image.size, brush_size)
            return draw_brush_cursor_ui(canvas, position[0], position[1], radius)
        position = (
            destination[0] + raw_image.width // 2,
            destination[1] + raw_image.height // 2,
        )
        return draw_mouse_pointer_ui(canvas, position[0], position[1])
    return canvas


def manifest_brush_size(
    animator_layer: object, frame_index: int, as_float: Callable[..., float]
) -> float:
    """Return the active brush tool size for the moving ring."""
    if not isinstance(animator_layer, Mapping):
        return 10.0
    raw_keyframes = animator_layer.get("brush_keyframes", [])
    if not isinstance(raw_keyframes, list) or not raw_keyframes:
        return 10.0
    selected: Mapping[str, object] = raw_keyframes[0]
    for keyframe in raw_keyframes:
        if not isinstance(keyframe, Mapping):
            continue
        keyframe_frame = int(as_float(keyframe.get("frame"), default=0.0))
        if keyframe_frame <= frame_index:
            selected = keyframe
        else:
            break
    return max(as_float(selected.get("size"), default=10.0), 2.0)


def brush_cursor_radius(
    image_size: tuple[int, int], manifest_brush_size: float
) -> float:
    """Scale the brush ring to the artwork, never below the tool size."""
    object_radius = max(image_size) * _BRUSH_OBJECT_RADIUS_SCALE
    tool_radius = max(manifest_brush_size, 2.0) / 2.0
    return max(object_radius, tool_radius, _BRUSH_MIN_RADIUS)


def brush_cursor_position(
    destination: tuple[int, int],
    image_size: tuple[int, int],
    progress: float,
    source_direction: str,
    motion: str,
) -> tuple[float, float]:
    """Return the brush-ring position at the reveal frontier."""
    width, height = image_size
    normalized_progress = min(max(progress, 0.0), 1.0)
    direction = source_direction.lower() or (
        "top" if motion.lower() == "vertical" else "left"
    )
    local_x = width * normalized_progress
    local_y = height / 2.0
    if direction == "left":
        local_x = width * (1.0 - normalized_progress)
    elif direction == "top":
        local_x = width / 2.0
        local_y = height * normalized_progress
    elif direction == "bottom":
        local_x = width / 2.0
        local_y = height * (1.0 - normalized_progress)
    return destination[0] + local_x, destination[1] + local_y


def draw_brush_cursor_ui(canvas: object, x: float, y: float, radius: float) -> object:
    """Draw a high-contrast brush ring with a small center mark."""
    from PIL import Image, ImageDraw

    if not isinstance(canvas, Image.Image):
        raise TypeError("Brush UI requires a Pillow canvas")
    draw = ImageDraw.Draw(canvas, "RGBA")
    visible_radius = max(radius, _BRUSH_MIN_RADIUS)
    bounds = (
        int(x - visible_radius),
        int(y - visible_radius),
        int(x + visible_radius),
        int(y + visible_radius),
    )
    draw.ellipse(bounds, outline=(0, 0, 0, 220), width=4)
    draw.ellipse(bounds, outline=(255, 255, 255, 235), width=2)
    draw.ellipse(
        (int(x - 2), int(y - 2), int(x + 2), int(y + 2)),
        fill=(255, 255, 255, 235),
    )
    return canvas


def draw_mouse_pointer_ui(canvas: object, x: float, y: float) -> object:
    """Draw the supplied macOS pointer asset at the active drag position."""
    from PIL import Image

    if not isinstance(canvas, Image.Image):
        raise TypeError("Mouse pointer UI requires a Pillow canvas")
    cursor_path = Path(__file__).resolve().parents[3] / "assets" / "macos_cursor.png"
    if not cursor_path.is_file():
        return canvas
    cursor = Image.open(cursor_path).convert("RGBA")
    cursor = cursor.resize(
        (_MOUSE_POINTER_SIZE, _MOUSE_POINTER_SIZE), Image.Resampling.LANCZOS
    )
    canvas.alpha_composite(cursor, dest=(int(x), int(y)))
    return canvas
