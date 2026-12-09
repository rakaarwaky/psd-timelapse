"""Stateless manifest UI drawing helpers."""

import functools
from collections.abc import Callable, Mapping
from pathlib import Path

from PIL import Image, ImageDraw

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    select_keyframe_at_frame,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    BRUSH_MIN_RADIUS,
    BRUSH_OBJECT_RADIUS_SCALE,
    MOUSE_POINTER_SIZE,
)
from modules.compositor.src.taxonomy_compositor_error import CompositorError


def manifest_brush_size(
    animator_layer: object, frame_index: int, as_float: Callable[..., float]
) -> float:
    """Return the active brush tool size for the moving ring."""
    if not isinstance(animator_layer, Mapping):
        return 10.0
    raw_keyframes = animator_layer.get("brush_keyframes", [])
    if not isinstance(raw_keyframes, list) or not raw_keyframes:
        return 10.0
    selected = select_keyframe_at_frame(raw_keyframes, frame_index)
    if selected is None:
        selected = raw_keyframes[0]
    return max(as_float(selected.get("size"), default=10.0), 2.0)


def brush_cursor_radius(image_size: tuple[int, int], brush_size: float) -> float:
    """Scale the brush ring to the artwork, never below the tool size."""
    object_radius = max(image_size) * BRUSH_OBJECT_RADIUS_SCALE
    tool_radius = max(brush_size, 2.0) / 2.0
    return max(object_radius, tool_radius, BRUSH_MIN_RADIUS)


def _brush_local_position(
    width: int,
    height: int,
    progress: float,
    direction: str,
) -> tuple[float, float]:
    """Return local cursor offset from top-left for an already-resolved direction."""
    normalized_progress = min(max(progress, 0.0), 1.0)
    local_x = width * normalized_progress
    local_y = height / 2.0
    if direction == "right":
        local_x = width * (1.0 - normalized_progress)
    elif direction == "top":
        local_x = width / 2.0
        local_y = height * normalized_progress
    elif direction == "bottom":
        local_x = width / 2.0
        local_y = height * (1.0 - normalized_progress)
    return local_x, local_y


def brush_cursor_position(
    destination: tuple[int, int],
    image_size: tuple[int, int],
    progress: float,
    source_direction: str,
    motion: str,
) -> tuple[float, float]:
    """Return the brush-ring position at the reveal frontier."""
    width, height = image_size
    direction = source_direction.lower() or (
        "top" if motion.lower() == "vertical" else "left"
    )
    local_x, local_y = _brush_local_position(width, height, progress, direction)
    return destination[0] + local_x, destination[1] + local_y


def draw_brush_cursor_ui(canvas: object, x: float, y: float, radius: float) -> object:
    """Draw a high-contrast brush ring with a small center mark."""
    if not isinstance(canvas, Image.Image):
        raise TypeError("Brush UI requires a Pillow canvas")
    draw = ImageDraw.Draw(canvas, "RGBA")
    visible_radius = max(radius, BRUSH_MIN_RADIUS)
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


@functools.lru_cache(maxsize=4)
def _load_mouse_cursor() -> Image.Image:
    """Load and resize the macOS cursor asset once.

    The cursor asset is a required interaction asset per FR-001; a missing
    asset raises a capability-owned error naming the missing path.
    """
    cursor_path = Path(__file__).resolve().parents[3] / "assets" / "macos_cursor.png"
    if not cursor_path.is_file():
        raise CompositorError(
            f"Required interaction asset missing: {cursor_path}"
        )
    cursor = Image.open(cursor_path).convert("RGBA")
    return cursor.resize(
        (MOUSE_POINTER_SIZE, MOUSE_POINTER_SIZE), Image.Resampling.LANCZOS
    )


def draw_mouse_pointer_ui(canvas: object, x: float, y: float) -> object:
    """Draw the supplied macOS pointer asset at the active drag position."""
    if not isinstance(canvas, Image.Image):
        raise TypeError("Mouse pointer UI requires a Pillow canvas")
    cursor = _load_mouse_cursor()
    canvas.alpha_composite(cursor, dest=(int(x), int(y)))
    return canvas
