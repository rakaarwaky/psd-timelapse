# PURPOSE: Pure motion computation functions (taxonomy layer).
#
# Stateless mathematical functions used by agent and capabilities.
# No I/O — pure computation only.

from typing import List

from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D


def calculate_centroid(points: List[Point2D]) -> Point2D:
    """Calculate the centroid of a list of points."""
    if not points:
        return Point2D(x=0, y=0)
    sum_x = sum(p.x for p in points)
    sum_y = sum(p.y for p in points)
    return Point2D(x=sum_x / len(points), y=sum_y / len(points))


def calculate_coverage(area: float, canvas_area: float) -> float:
    """Calculate coverage ratio."""
    return area / max(canvas_area, 1)


def calculate_timestamp(frame: int, fps: int) -> float:
    """Calculate timestamp from frame and fps."""
    return frame / max(fps, 1)


def get_points_for_layer(path_points: list, index: int) -> list:
    """Safely get points for a layer index."""
    if index < len(path_points):
        return path_points[index]
    return []


def resolve_action_hint(coverage: float) -> object:
    """Resolve action hint from coverage ratio."""
    from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import ActionHint
    if coverage < 0.05:
        return ActionHint.DETAIL if hasattr(ActionHint, "DETAIL") else ActionHint
    elif coverage > 0.5:
        return ActionHint.BROAD if hasattr(ActionHint, "BROAD") else ActionHint
    else:
        return ActionHint.STANDARD if hasattr(ActionHint, "STANDARD") else ActionHint


def has_points(path: object) -> bool:
    """Check if path has points."""
    if not hasattr(path, "points"):
        return False
    return len(path.points) > 0


__all__ = [
    "calculate_centroid",
    "calculate_coverage",
    "calculate_timestamp",
    "get_points_for_layer",
    "resolve_action_hint",
    "has_points",
    "interpolate_opacity",
    "align_to_container",
    "calculate_segment_duration",
    "calculate_layer_coverage",
]


def interpolate_opacity(start_op: float, target_op: float, progress: float) -> float:
    """Linearly interpolate opacity."""
    return start_op + (target_op - start_op) * progress


def align_to_container(
    entity_pos: Vector2,
    entity_size: object,
    container_size: object,
    alignment: object,
) -> Vector2:
    """Calculate aligned position based on container constraints."""
    new_x = entity_pos.x
    new_y = entity_pos.y
    from modules.shared.src.animator.taxonomy_animator_vo import Alignment
    if alignment == Alignment.CENTER:
        new_x = (container_size.width - entity_size.width) / 2
        new_y = (container_size.height - entity_size.height) / 2
    return Vector2(x=new_x, y=new_y)


def calculate_segment_duration(frames: int, frame_rate: object) -> object:
    """Calculate duration based on frame count and rate."""
    from modules.shared.src.animator.taxonomy_animator_domain_vo import BaseDuration
    seconds = frames / frame_rate.value
    return BaseDuration(seconds=seconds)


def calculate_layer_coverage(layer: object, viewport_width: int, viewport_height: int) -> float:
    """Calculate coverage of a layer relative to the viewport area."""
    bounds = getattr(layer, "bounds", None)
    if not bounds:
        return 0.0
    area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)
    canvas_area = viewport_width * viewport_height
    return calculate_coverage(area, canvas_area)


