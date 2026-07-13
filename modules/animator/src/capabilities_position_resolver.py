"""
Module: capabilities_position_resolver.py
"""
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
from modules.shared.src.animator.contract_position_resolver_protocol import (
    PositionResolverProtocol,
)

import math

from modules.shared.src.animator.taxonomy_animator_utils_impl import _AnimRNG


# ============================================================
# SECTION: capabilities_position_calculator
# ============================================================

class PositionResolver(PositionResolverProtocol):
    @staticmethod
    def calculate_start_end_positions(
        layer_bounds: Rect, brush_size: float
    ) -> tuple[Vector2, Vector2]:
        """
        Calculate start and end positions for the brush path.

        Direction is fully determined by Aspect Ratio:
        - Width >= Height: Horizontal Swipe (Left -> Right)
        - Height > Width: Vertical Swipe (Top -> Bottom)

        Returns:
            (start_position, end_position)
        """
        radius = brush_size / 2.0

        # Overshoot ensures the brush completely clears the object at the end
        overshoot = radius * 1.2

        # Start Offset ensures the brush starts completely outside the object
        # 1.2 * radius gives a safe margin
        start_offset = radius * 1.2

        # Determine Direction based on Aspect Ratio
        is_vertical = layer_bounds.height > layer_bounds.width

        # Common Center coordinates
        center_x = layer_bounds.center().x
        center_y = layer_bounds.center().y

        if is_vertical:
            # Vertical Swipe (Top -> Bottom)
            # Start: Top (Outside)
            start_y = layer_bounds.y - start_offset
            start = Vector2(center_x, start_y)

            # End: Bottom (Outside)
            end_y = layer_bounds.bottom + overshoot
            end = Vector2(center_x, end_y)
        else:
            # Horizontal Swipe (Left -> Right)
            # Start: Left (Outside)
            start_x = layer_bounds.x - start_offset
            start = Vector2(start_x, center_y)

            # End: Right (Outside)
            end_x = layer_bounds.right + overshoot
            end = Vector2(end_x, center_y)

        return start, end

# ============================================================
# SECTION: capabilities_direction_resolver
# ============================================================

class DirectionResolver:
    @staticmethod
    def resolve_direction(raw: str) -> LayoutDirection:
        """
        Normalisasi string input menjadi LayoutDirection enum.
        Fallback ke HORIZONTAL jika tidak dikenali.
        """
        normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
        try:
            return LayoutDirection(normalized)
        except ValueError:
            try:
                return LayoutDirection[normalized.upper()]
            except KeyError:
                return LayoutDirection.HORIZONTAL

    @staticmethod
    def is_primary_axis(direction: LayoutDirection) -> bool:
        """
        Cek apakah direction berada di primary axis (horizontal/vertical).
        Diagonal dianggap bukan primary.
        """
        return direction.is_horizontal or direction.is_vertical

    @staticmethod
    def get_motion_vector(direction: LayoutDirection) -> tuple[float, float]:
        """
        Konversi LayoutDirection ke unit vector (dx, dy) untuk motion path.
        """
        vectors = {
            LayoutDirection.HORIZONTAL: (1.0, 0.0),
            LayoutDirection.VERTICAL: (0.0, 1.0),
            LayoutDirection.DIAGONAL_DOWN: (0.707, 0.707),
            LayoutDirection.DIAGONAL_UP: (0.707, -0.707),
        }
        return vectors.get(direction, (1.0, 0.0))

# ============================================================
# SECTION: capabilities_anchor_point_resolver
# ============================================================

class AnchorResolver:
    @staticmethod
    def resolve_anchor_to_pixels(
        anchor: AnchorPoint,
        layer_width: float,
        layer_height: float,
    ) -> tuple[float, float]:
        """
        Konversi AnchorPoint enum ke koordinat pixel absolut
        berdasarkan dimensi layer.

        Returns:
            Tuple (pixel_x, pixel_y).
        """
        nx, ny = anchor.coordinates
        return (nx * layer_width, ny * layer_height)

    @staticmethod
    def flip_anchor_horizontal(anchor: AnchorPoint) -> AnchorPoint:
        """Flip anchor secara horizontal untuk mirror animation."""
        return anchor.flip_horizontal()

    @staticmethod
    def flip_anchor_vertical(anchor: AnchorPoint) -> AnchorPoint:
        """Flip anchor secara vertikal untuk flip animation."""
        return anchor.flip_vertical()

# ============================================================
# SECTION: capabilities_action_hint_resolver
# ============================================================

class ActionHintResolver:
    @staticmethod
    def extract_action_hint(layer_name: str) -> tuple[ActionHint, str]:
        """
        Ekstrak ActionHint dari nama layer.
        Returns: (hint, clean_name tanpa prefix hint).
        """
        return ActionHint.from_name(layer_name)

    @staticmethod
    def should_force_drag(hint: ActionHint) -> bool:
        """Cek apakah hint memaksa animasi DRAG."""
        return hint == ActionHint.DRAG

    @staticmethod
    def should_force_brush(hint: ActionHint) -> bool:
        """Cek apakah hint memaksa animasi BRUSH."""
        return hint == ActionHint.BRUSH

    @staticmethod
    def has_hint(hint: ActionHint) -> bool:
        """Cek apakah ada hint spesifik (bukan NONE)."""
        return hint.is_specified()

# ============================================================
# SECTION: capabilities_jitter_operations
# ============================================================


class JitterEngine:
    @staticmethod
    def apply_micro_jitter(
        point: PathPoint,
        time: float,
        amplitude: float = 0.5,
        frequency: float = 2.0,
    ) -> PathPoint:
        """Apply human-like micro-jitter to a path point unless it is precision locked."""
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

    @staticmethod
    def describe_jitter() -> str:
        """Return jitter capability summary."""
        return (
            "Micro-jitter Engine: Simulates human hand variance via periodic and "
            "stochastic noise."
        )


extract_action_hint = ActionHintResolver.extract_action_hint
flip_anchor_horizontal = AnchorResolver.flip_anchor_horizontal
flip_anchor_vertical = AnchorResolver.flip_anchor_vertical
get_motion_vector = DirectionResolver.get_motion_vector
has_hint = ActionHintResolver.has_hint
is_primary_axis = DirectionResolver.is_primary_axis
should_force_brush = ActionHintResolver.should_force_brush
should_force_drag = ActionHintResolver.should_force_drag

