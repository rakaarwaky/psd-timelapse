# PURPOSE: Shared animator utility re-exports (capability layer).
#
# Re-exports from the shared taxonomy layer for backwards compatibility.
# Canonical location: modules.shared.src.animator.taxonomy_animator_utils_impl

from modules.shared.src.animator.contract_animator_utils_protocol import (
    AnimatorUtilsProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.animator.taxonomy_animator_bezier_math import (
    cubic_bezier_point,
)
from modules.shared.src.animator.taxonomy_animator_utils_impl import (
    AnimatorUtils,
    _AnimRNG,
)


class AnimatorUtilsFacade(AnimatorUtilsProtocol):
    """Facade re-exporting shared AnimatorUtils for backwards compatibility."""

    @staticmethod
    def interpolate_linear(start: Vector2, end: Vector2, t: float) -> tuple:
        return AnimatorUtils.interpolate_linear(start, end, t)

    @staticmethod
    def calculate_start_end_positions(layer_bounds: object, brush_size: float) -> tuple:
        return AnimatorUtils.calculate_start_end_positions(layer_bounds, brush_size)

    @staticmethod
    def interpolate_path(path: object, progress: float) -> object:
        return AnimatorUtils.interpolate_path(path, progress)

    @staticmethod
    def generate_motion(start: Vector2, end: Vector2, duration: float, segments: int = 600) -> object:
        return AnimatorUtils.generate_motion(start, end, duration, segments)

    @staticmethod
    def generate_quadratic_motion(start: Vector2, control: Vector2, end: Vector2, duration: float, segments: int = 600) -> object:
        return AnimatorUtils.generate_quadratic_motion(start, control, end, duration, segments)

    @staticmethod
    def to_dto(obj: object) -> dict:
        return AnimatorUtils.to_dto(obj)


animator_random = _AnimRNG()
describe_temporal_module = AnimatorUtils.describe_module

__all__ = [
    "cubic_bezier_point",
    "AnimatorUtils",
    "_AnimRNG",
    "animator_random",
    "describe_temporal_module",
]
