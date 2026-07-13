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
]

