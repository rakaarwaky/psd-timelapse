# PURPOSE: Motion computation capabilities (capability layer).
#
# Pure business logic for motion calculations. No I/O.

from typing import List

from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BaseAlignment,
    BaseMotionPath,
    BaseVector2,
    SpatialDimension,
)
from modules.shared.src.animator.taxonomy_animator_vo import Alignment
from modules.shared.src.animator.contract_motion_computation_protocol import (
    MotionComputationProtocol,
)


class MotionComputation(MotionComputationProtocol):
    @staticmethod
    def calculate_centroid(points: List[Point2D]) -> Point2D:
        """Calculate the centroid of a list of points."""
        if not points:
            return Point2D(x=0, y=0)
        sum_x = sum(p.x for p in points)
        sum_y = sum(p.y for p in points)
        return Point2D(x=sum_x / len(points), y=sum_y / len(points))

    @staticmethod
    def align_to_container(
        entity_pos: Vector2,
        entity_size: SpatialDimension,
        container_size: SpatialDimension,
        alignment: BaseAlignment,
    ) -> Vector2:
        """Calculate aligned position based on container constraints."""
        new_x = entity_pos.x
        new_y = entity_pos.y
        if alignment == Alignment.CENTER:
            new_x = (container_size.width - entity_size.width) / 2
            new_y = (container_size.height - entity_size.height) / 2
        return Vector2(x=new_x, y=new_y)

    @staticmethod
    def validate_motion_path(path: BaseMotionPath) -> bool:
        """Validate the integrity of a motion path."""
        if not hasattr(path, "points"):
            return False
        return len(path.points) > 0

    @staticmethod
    def create_base_vector(x: float, y: float) -> BaseVector2:
        """Create a base vector for internal capability calculations."""
        return BaseVector2(x=x, y=y)

    @staticmethod
    def resolve_action_hint(coverage: float) -> object:
        """Resolve action hint from coverage ratio."""
        from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import ActionHint
        if coverage < 0.05:
            return ActionHint.DETAIL if hasattr(ActionHint, "DETAIL") else ActionHint
        elif coverage > 0.5:
            return ActionHint.BROAD if hasattr(ActionHint, "BROAD") else ActionHint
        else:
            return ActionHint.STANDARD if hasattr(ActionHint, "STANDARD") else ActionHint

    @staticmethod
    def calculate_coverage(area: float, canvas_area: float) -> float:
        """Calculate coverage ratio."""
        return area / max(canvas_area, 1)

    @staticmethod
    def calculate_timestamp(frame: int, fps: int) -> float:
        """Calculate timestamp from frame and fps."""
        return frame / max(fps, 1)

    @staticmethod
    def get_points_for_layer(path_points: list, index: int) -> list:
        """Safely get points for a layer index."""
        if index < len(path_points):
            return path_points[index]
        return []

    @staticmethod
    def has_points(path: object) -> bool:
        """Check if path has points."""
        if not hasattr(path, "points"):
            return False
        return len(path.points) > 0
