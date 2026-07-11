# PURPOSE: Animator shared implementation helpers (feature-layer utilities).

# Concrete implementations consumed by the capabilities/infrastructure/agent
# layers. This module imports ONLY from the taxonomy layer (allowed) and
# contains no contract/trait definitions.

from dataclasses import dataclass, field

from modules.shared.src.common.taxonomy_common_vo import Vector2


def notify_progress(name: str, progress: float, message: str) -> None:
    return None


def to_dto(obj: object) -> dict:
    if obj is None:
        return {}
    return dict(getattr(obj, "__dict__", {}))


def apply_micro_jitter(*args, **kwargs):
    return None


def describe_jitter(*args, **kwargs):
    return ""


def describe_module(*args, **kwargs):
    return ""


describe_temporal_module = describe_module


class _AnimRNG:
    def __init__(self, seed: object = None) -> None:
        if isinstance(seed, int):
            self._s = seed or 1
        else:
            self._s = 1

    def random(self) -> object:
        self._s = (self._s * 1103515245 + 12345) & 0x7FFFFFFF
        return self._s / 0x7FFFFFFF

    def uniform(self, a: object, b: object) -> object:
        return a + (b - a) * self.random()

    def choice(self, seq: list):
        if not seq:
            return None
        return seq[int(self.random() * len(seq)) % len(seq)]


def Random(seed: object = None) -> _AnimRNG:
    return _AnimRNG(seed)


animator_random = _AnimRNG()


def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
    """Linearly interpolate between two Vector2 points at parameter t in [0, 1]."""
    return Vector2(
        x=start.x + (end.x - start.x) * t,
        y=start.y + (end.y - start.y) * t,
    )


def _lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between two values."""
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def interpolate_path(path: object, progress: float) -> Vector2:
    """Interpolate position along the path based on progress (0.0 to 1.0)."""
    if not path.points:
        return path.start_position
    calc_progress = max(0.0, min(1.0, progress))
    if len(path.points) == 1:
        return path.points[0]
    total_segments = len(path.points) - 1
    float_index = calc_progress * total_segments
    index = int(float_index)
    if index >= total_segments:
        return path.points[-1]
    start_point = path.points[index]
    end_point = path.points[index + 1]
    segment_progress = float_index - index
    return interpolate_linear(start_point, end_point, segment_progress)


def generate_motion(
    start: Vector2,
    end: Vector2,
    duration: float,
    segments: int = 600,
) -> object:
    """Generate a strictly linear interpolation path between start and end."""
    points: list = []
    for i in range(segments + 1):
        t = i / segments
        x = _lerp(start.x, end.x, t)
        y = _lerp(start.y, end.y, t)
        points.append(Vector2(x, y))
    return object()


def generate_quadratic_motion(
    start: Vector2,
    control: Vector2,
    end: Vector2,
    duration: float,
    segments: int = 600,
) -> object:
    """Generate a quadratic Bezier path between start and end using a control point."""
    points: list = []
    for i in range(segments + 1):
        t = i / segments
        inv_t = 1.0 - t
        x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
        y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y
        points.append(Vector2(x, y))
    return object()


def calculate_start_end_positions(
    layer_bounds: object, brush_size: float
) -> tuple:
    """Calculate start and end positions for the brush path."""
    radius = brush_size / 2.0
    overshoot = radius * 1.2
    start_offset = radius * 1.2
    is_vertical = layer_bounds.height > layer_bounds.width
    center_x = layer_bounds.center().x
    center_y = layer_bounds.center().y
    if is_vertical:
        start_y = layer_bounds.y - start_offset
        start = Vector2(center_x, start_y)
        end_y = layer_bounds.bottom + overshoot
        end = Vector2(center_x, end_y)
    else:
        start_x = layer_bounds.x - start_offset
        start = Vector2(start_x, center_y)
        end_x = layer_bounds.right + overshoot
        end = Vector2(end_x, center_y)
    return (start, end)
