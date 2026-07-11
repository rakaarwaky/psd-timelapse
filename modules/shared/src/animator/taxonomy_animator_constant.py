# PURPOSE: Animator domain enumerations (taxonomy layer).

from enum import StrEnum

from modules.shared.src.common.taxonomy_common_vo import Vector2


class ActionType(StrEnum):
    GENERIC = "generic"
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"


class ActionCategory(StrEnum):
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"
    EFFECT = "effect"
    STRUCTURAL = "structural"
    DRAG = "drag"


class Alignment(StrEnum):
    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


class BrushPathType(StrEnum):
    CURVED = "curved"
    STRAIGHT = "straight"


class BrushType(StrEnum):
    ROUND = "round"
    FLAT = "flat"
    SOFT = "soft"


class CursorType(StrEnum):
    BRUSH = "brush"
    DRAG = "drag"
    ERASER = "eraser"


class EasingFunction(StrEnum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"


class EmotionalState(StrEnum):
    FOCUSED = "focused"
    NEUTRAL = "neutral"
    RELAXED = "relaxed"


class LayoutDirection(StrEnum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    DIAGONAL_UP = "diagonal_up"
    DIAGONAL_DOWN = "diagonal_down"


class Speed(StrEnum):
    ZERO = "zero"
    SLOW = "slow"
    NORMAL = "normal"
    FAST = "fast"


class VisibilityState(StrEnum):
    VISIBLE = "visible"
    HIDDEN = "hidden"


class TemporalViolationType(StrEnum):
    FRAME_SKIP = "FRAME_SKIP"
    EFFECT_BEFORE_CAUSE = "EFFECT_BEFORE_CAUSE"
    CIRCULAR_DEPENDENCY = "CIRCULAR_DEPENDENCY"


def cubic_bezier_point(
    p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float
) -> Vector2:
    """Pure cubic Bézier evaluation at parameter ``t`` (taxonomy-layer math).

    Shared by capabilities (curve generation) and the infrastructure port
    implementation. No I/O — safe to live in the taxonomy layer.
    """
    u = 1 - t
    tt = t * t
    uu = u * u
    x = (uu * p0.x) + (3 * uu * t * p1.x) + (3 * u * tt * p2.x) + (tt * t * p3.x)
    y = (uu * p0.y) + (3 * uu * t * p1.y) + (3 * u * tt * p2.y) + (tt * t * p3.y)
    return Vector2(x, y)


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

    def gauss(self, mu: float = 0.0, sigma: float = 1.0) -> float:
        import random
        return random.gauss(mu, sigma)


class AnimatorUtils:
    @staticmethod
    def notify_progress(name: str, progress: float, message: str) -> None:
        return None

    @staticmethod
    def to_dto(obj: object) -> dict:
        if obj is None:
            return {}
        return dict(getattr(obj, "__dict__", {}))

    @staticmethod
    def apply_micro_jitter(*args, **kwargs):
        return None

    @staticmethod
    def describe_jitter(*args, **kwargs):
        return ""

    @staticmethod
    def describe_module(*args, **kwargs):
        return ""

    @staticmethod
    def Random(seed: object = None) -> _AnimRNG:
        return _AnimRNG(seed)

    @staticmethod
    def interpolate_linear(start, end, t: float):
        return (
            start.x + (end.x - start.x) * t,
            start.y + (end.y - start.y) * t,
        )

    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        t = max(0.0, min(1.0, t))
        return a + (b - a) * t

    @staticmethod
    def interpolate_path(path: object, progress: float):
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
        return AnimatorUtils._lerp(start_point.x, end_point.x, segment_progress), AnimatorUtils._lerp(start_point.y, end_point.y, segment_progress)

    @staticmethod
    def generate_motion(start, end, duration: float, segments: int = 600) -> object:
        points: list = []
        for i in range(segments + 1):
            t = i / segments
            x = AnimatorUtils._lerp(start.x, end.x, t)
            y = AnimatorUtils._lerp(start.y, end.y, t)
            points.append((x, y))
        return object()

    @staticmethod
    def generate_quadratic_motion(start, control, end, duration: float, segments: int = 600) -> object:
        points: list = []
        for i in range(segments + 1):
            t = i / segments
            inv_t = 1.0 - t
            x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
            y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y
            points.append((x, y))
        return object()

    @staticmethod
    def calculate_start_end_positions(layer_bounds: object, brush_size: float) -> tuple:
        radius = brush_size / 2.0
        overshoot = radius * 1.2
        start_offset = radius * 1.2
        is_vertical = layer_bounds.height > layer_bounds.width
        center_x = layer_bounds.center().x
        center_y = layer_bounds.center().y
        if is_vertical:
            start_y = layer_bounds.y - start_offset
            start = (center_x, start_y)
            end_y = layer_bounds.bottom + overshoot
            end = (center_x, end_y)
        else:
            start_x = layer_bounds.x - start_offset
            start = (start_x, center_y)
            end_x = layer_bounds.right + overshoot
            end = (end_x, center_y)
        return (start, end)


animator_random = _AnimRNG()
describe_temporal_module = AnimatorUtils.describe_module
