# PURPOSE: Animator shared implementation helpers (feature-layer utilities).

# Concrete implementations consumed by the capabilities/infrastructure/agent
# layers. This module imports ONLY from the taxonomy layer (allowed) and
# contains no contract/trait definitions.

from dataclasses import dataclass, field

from modules.shared.src.common.taxonomy_common_vo import Vector2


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
    def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
        return Vector2(
            x=start.x + (end.x - start.x) * t,
            y=start.y + (end.y - start.y) * t,
        )

    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        t = max(0.0, min(1.0, t))
        return a + (b - a) * t

    @staticmethod
    def interpolate_path(path: object, progress: float) -> Vector2:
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
        return AnimatorUtils.interpolate_linear(start_point, end_point, segment_progress)

    @staticmethod
    def generate_motion(
        start: Vector2,
        end: Vector2,
        duration: float,
        segments: int = 600,
    ) -> object:
        points: list = []
        for i in range(segments + 1):
            t = i / segments
            x = AnimatorUtils._lerp(start.x, end.x, t)
            y = AnimatorUtils._lerp(start.y, end.y, t)
            points.append(Vector2(x, y))
        return object()

    @staticmethod
    def generate_quadratic_motion(
        start: Vector2,
        control: Vector2,
        end: Vector2,
        duration: float,
        segments: int = 600,
    ) -> object:
        points: list = []
        for i in range(segments + 1):
            t = i / segments
            inv_t = 1.0 - t
            x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
            y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y
            points.append(Vector2(x, y))
        return object()

    @staticmethod
    def calculate_start_end_positions(
        layer_bounds: object, brush_size: float
    ) -> tuple:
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


animator_random = _AnimRNG()
describe_temporal_module = AnimatorUtils.describe_module

__all__ = [
    "AnimatorUtils",
    "animator_random",
    "describe_temporal_module",
]
