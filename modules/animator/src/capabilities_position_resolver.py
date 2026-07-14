"""Module: capabilities_position_resolver.py

Responsibilities:
- Calculate start and end positions for brush/drag animations.
- Normalize and resolve layout directions.
- Resolve anchor points to pixel values and handle mirror/flip operations.
"""

from modules.shared.src.common.taxonomy_common_vo import (
    Vector2,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    Rect,
    AnchorPoint,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    LayoutDirection,
)
from modules.shared.src.animator.contract_position_resolver_protocol import PositionResolverProtocol
from modules.shared.src.animator.taxonomy_animator_constant import (
    BRUSH_OVERSHOOT_FACTOR,
    BRUSH_RADIUS_DIVISOR,
    BRUSH_START_OFFSET_FACTOR,
    DIAGONAL_COMPONENT,
)

class PositionResolver(PositionResolverProtocol):

    @staticmethod
    def calculate_start_end_positions(
        layer_bounds: Rect, brush_size: float
    ) -> tuple[Vector2, Vector2]:
        radius = brush_size / BRUSH_RADIUS_DIVISOR
        overshoot = radius * BRUSH_OVERSHOOT_FACTOR
        start_offset = radius * BRUSH_START_OFFSET_FACTOR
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
        return start, end

    @staticmethod
    def resolve_direction(raw: str) -> LayoutDirection:
        normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
        try:
            return LayoutDirection(normalized)
        except ValueError:
            try:
                return LayoutDirection[normalized.upper()]
            except KeyError:
                return LayoutDirection.HORIZONTAL

    @staticmethod
    def get_motion_vector(direction: LayoutDirection) -> tuple[float, float]:
        vectors = {
            LayoutDirection.HORIZONTAL: (1.0, 0.0),
            LayoutDirection.VERTICAL: (0.0, 1.0),
            LayoutDirection.DIAGONAL_DOWN: (DIAGONAL_COMPONENT, DIAGONAL_COMPONENT),
            LayoutDirection.DIAGONAL_UP: (DIAGONAL_COMPONENT, -DIAGONAL_COMPONENT),
        }
        return vectors.get(direction, (1.0, 0.0))

    @staticmethod
    def resolve_anchor_to_pixels(
        anchor: AnchorPoint,
        layer_width: float,
        layer_height: float,
    ) -> tuple[float, float]:
        nx, ny = anchor.coordinates
        return (nx * layer_width, ny * layer_height)
