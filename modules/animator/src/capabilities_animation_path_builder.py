"""
Purpose: Builds animation paths (cubic Bezier) for brush and drag motions.
"""

from __future__ import annotations
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    Vector2,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    PathDirection,
)
from modules.shared.src.animator.taxonomy_animator_bezier_vo import cubic_bezier_point
from modules.shared.src.animator.contract_animation_path_builder_protocol import (
    AnimationPathBuilderProtocol,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    BRUSH_PATH_SEGMENTS,
    DEFAULT_SEGMENTS,
    PATH_MARGIN,
    CONTROL_POINT_OFFSET_Y,
)

class AnimationPathBuilder(AnimationPathBuilderProtocol):

    @staticmethod
    def generate_bezier_curve(
        p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, segments: int = DEFAULT_SEGMENTS
    ) -> list[Vector2]:
        points: list[Vector2] = []
        for i in range(segments + 1):
            t = i / segments
            points.append(cubic_bezier_point(p0, p1, p2, p3, t))
        return points

    @staticmethod
    def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
        t = max(0.0, min(1.0, t))
        x = start.x + (end.x - start.x) * t
        y = start.y + (end.y - start.y) * t
        return Vector2(x, y)

    @staticmethod
    def ease_in_out(t: float) -> float:
        if t < 0.5:
            return 4 * t * t * t
        return 1 - pow(-2 * t + 2, 3) / 2

    @staticmethod
    def interpolate_path(path: AnimationPath, progress: float) -> Vector2:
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
        return AnimationPathBuilder.interpolate_linear(start_point, end_point, segment_progress)

    @staticmethod
    def normalize_path_direction(raw: str) -> PathDirection:
        normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
        try:
            return PathDirection(normalized)
        except ValueError:
            try:
                return PathDirection[normalized.upper()]
            except KeyError:
                return PathDirection.RIGHT

    @staticmethod
    def generate_quadratic_motion(
        start: Vector2,
        control: Vector2,
        end: Vector2,
        duration: float,
        segments: int = BRUSH_PATH_SEGMENTS,
    ) -> AnimationPath:
        points: list[Vector2] = []
        for i in range(segments + 1):
            t = i / segments
            inv_t = 1.0 - t
            x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
            y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y
            points.append(Vector2(x, y))
        return AnimationPath(
            points=points, duration=duration, start_position=start, end_position=end
        )

    @staticmethod
    def create_animation_path(
        target: Vector2,
        viewport_width: int,
        viewport_height: int,
        path_type: str = "bezier",
        **kwargs: Any,
    ) -> AnimationPath:
        if path_type == "linear":
            start: Vector2 = kwargs.get("start_position", Vector2(0, 0))  # type: ignore[assignment]
            duration: float = kwargs.get("duration", 1.0)  # type: ignore[assignment]
            return AnimationPath(
                points=[start, target],
                duration=duration,
                start_position=start,
                end_position=target,
            )
        else:
            margin = PATH_MARGIN
            start = kwargs.get("start_position", Vector2(-margin, target.y))  # type: ignore[assignment]
            mid_x = (start.x + target.x) / 2
            mid_y = (start.y + target.y) / 2 + CONTROL_POINT_OFFSET_Y
            control = Vector2(mid_x, mid_y)
            duration = kwargs.get("duration", 0.8)  # type: ignore[assignment]
            segments = DEFAULT_SEGMENTS
            points: list[Vector2] = []
            for i in range(segments + 1):
                t = i / segments
                inv_t = 1.0 - t
                x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * target.x
                y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * target.y
                points.append(Vector2(x, y))
            return AnimationPath(
                points=points, duration=duration, start_position=start, end_position=target
            )
