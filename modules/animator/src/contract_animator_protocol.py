# PURPOSE: Animator orchestrator contract (contract layer).
#
# Pure interface definition. Capabilities import domain types from
# taxonomy, and helper functions from capabilities_animator_utils.

from typing import Protocol, runtime_checkable

from modules.shared.src.animator.contract_animator_state_protocol import (
    AnimatorProtocol,
)
from modules.shared.src.animator.contract_animate_brush_port import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.contract_animate_drag_port import (
    AnimateDragProtocol,
)
from modules.shared.src.animator.contract_generate_drag_path_port import (
    GenerateDragPathProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import AnimationPlan


@runtime_checkable
class AnimatorOrchestratorProtocol(Protocol):
    """Contract the animator orchestrator must satisfy.

    The orchestrator coordinates brush/drag/path generation capabilities and
    produces a timeline. Implementations live in the agent layer.
    """

    def build_plan(self, *args, **kwargs) -> AnimationPlan:
        """Build an animation plan from intent."""
        ...

    def calculate_timeline(self, *args, **kwargs) -> object:
        """Transform a plan into a timeline aggregate."""
        ...

    def run_brush(self, *args, **kwargs) -> object:
        """Execute a brush reveal sequence."""
        ...

    def run_drag(self, *args, **kwargs) -> object:
        """Execute a drag motion sequence."""
        ...


__all__ = [
    "AnimatorOrchestratorProtocol",
    "AnimatorProtocol",
    "AnimateBrushProtocol",
    "AnimateDragProtocol",
    "GenerateDragPathProtocol",
]
