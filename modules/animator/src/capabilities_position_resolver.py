"""Module: capabilities_position_resolver.py

Responsibilities:
- Calculate start and end positions for brush/drag animations.
- Normalize and resolve layout directions.
- Resolve anchor points to pixel values and handle mirror/flip operations.
- Extract action hints from layer names.
- Apply micro-jitter to path points.
"""

import math

from modules.shared.src.common.taxonomy_common_vo import (
    Vector2,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    Rect,
    AnchorPoint,
    PathPoint,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    LayoutDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    ActionHint,
)
from modules.shared.src.animator.taxonomy_animator_utils_impl import _AnimRNG
from modules.shared.src.animator.contract_position_resolver_protocol import PositionResolverProtocol

# ============================================================
# SECTION: capabilities_position_resolver
# ============================================================

class PositionResolver(PositionResolverProtocol):

    # [Public] Calculate start and end positions for the brush path
    @staticmethod
    def calculate_start_end_positions(
        layer_bounds: Rect, brush_size: float
    ) -> tuple[Vector2, Vector2]:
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
        return start, end

    # [Public] Normalisasi string input menjadi LayoutDirection enum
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

    # [Public] Cek apakah direction berada di primary axis
    @staticmethod
    def is_primary_axis(direction: LayoutDirection) -> bool:
        return direction.is_horizontal or direction.is_vertical

    # [Utility] Konversi LayoutDirection ke unit vector
    @staticmethod
    def get_motion_vector(direction: LayoutDirection) -> tuple[float, float]:
        vectors = {
            LayoutDirection.HORIZONTAL: (1.0, 0.0),
            LayoutDirection.VERTICAL: (0.0, 1.0),
            LayoutDirection.DIAGONAL_DOWN: (0.707, 0.707),
            LayoutDirection.DIAGONAL_UP: (0.707, -0.707),
        }
        return vectors.get(direction, (1.0, 0.0))

    # [Utility] Konversi AnchorPoint ke koordinat pixel absolut
    @staticmethod
    def resolve_anchor_to_pixels(
        anchor: AnchorPoint,
        layer_width: float,
        layer_height: float,
    ) -> tuple[float, float]:
        nx, ny = anchor.coordinates
        return (nx * layer_width, ny * layer_height)

    # [Utility] Flip anchor secara horizontal
    @staticmethod
    def flip_anchor_horizontal(anchor: AnchorPoint) -> AnchorPoint:
        return anchor.flip_horizontal()

    # [Utility] Flip anchor secara vertikal
    @staticmethod
    def flip_anchor_vertical(anchor: AnchorPoint) -> AnchorPoint:
        return anchor.flip_vertical()

    # [Utility] Ekstrak ActionHint dari nama layer
    @staticmethod
    def extract_action_hint(layer_name: str) -> tuple[ActionHint, str]:
        return ActionHint.from_name(layer_name)

    # [Utility] Cek apakah hint memaksa animasi DRAG
    @staticmethod
    def should_force_drag(hint: ActionHint) -> bool:
        return hint == ActionHint.DRAG

    # [Utility] Cek apakah hint memaksa animasi BRUSH
    @staticmethod
    def should_force_brush(hint: ActionHint) -> bool:
        return hint == ActionHint.BRUSH

    # [Utility] Cek apakah ada hint spesifik
    @staticmethod
    def has_hint(hint: ActionHint) -> bool:
        return hint.is_specified()

    # [Utility] Apply human-like micro-jitter to a path point
    @staticmethod
    def apply_micro_jitter(
        point: PathPoint,
        time: float,
        amplitude: float = 0.5,
        frequency: float = 2.0,
    ) -> PathPoint:
        if point.is_precision_point:
            return point
        jx = (
            math.sin(time * frequency * 2 * math.pi)
            * math.cos(time * frequency * 1.5 * math.pi)
            * amplitude
            * 0.5
        )
        jy = (
            math.cos(time * frequency * 2 * math.pi)
            * math.sin(time * frequency * 1.5 * math.pi)
            * amplitude
            * 0.5
        )
        rng = _AnimRNG(int(time * 1000))
        jx += rng.uniform(-amplitude * 0.1, amplitude * 0.1)
        jy += rng.uniform(-amplitude * 0.1, amplitude * 0.1)
        return PathPoint(
            x=point.x + jx,
            y=point.y + jy,
            time=point.time,
            is_precision_point=point.is_precision_point,
        )

    # [Utility] Return jitter capability summary
    @staticmethod
    def describe_jitter() -> str:
        return (
            "Micro-jitter Engine: Simulates human hand variance via periodic and "
            "stochastic noise."
        )


calculate_start_end_positions = PositionResolver.calculate_start_end_positions
resolve_direction = PositionResolver.resolve_direction
is_primary_axis = PositionResolver.is_primary_axis
get_motion_vector = PositionResolver.get_motion_vector
resolve_anchor_to_pixels = PositionResolver.resolve_anchor_to_pixels
flip_anchor_horizontal = PositionResolver.flip_anchor_horizontal
flip_anchor_vertical = PositionResolver.flip_anchor_vertical
extract_action_hint = PositionResolver.extract_action_hint
should_force_drag = PositionResolver.should_force_drag
should_force_brush = PositionResolver.should_force_brush
has_hint = PositionResolver.has_hint
apply_micro_jitter = PositionResolver.apply_micro_jitter
describe_jitter = PositionResolver.describe_jitter
