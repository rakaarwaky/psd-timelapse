# PURPOSE: Shared animator utility implementations (capability layer).
#
# Re-exports from the shared taxonomy layer for backwards compatibility.
# Canonical location: modules.shared.src.animator.taxonomy_animator_utils_impl

from modules.shared.src.animator.taxonomy_animator_bezier_math import (
    cubic_bezier_point,
)
from modules.shared.src.animator.taxonomy_animator_utils_impl import (
    AnimatorUtils,
    _AnimRNG,
)

animator_random = _AnimRNG()
describe_temporal_module = AnimatorUtils.describe_module

__all__ = [
    "cubic_bezier_point",
    "AnimatorUtils",
    "_AnimRNG",
    "animator_random",
    "describe_temporal_module",
]
