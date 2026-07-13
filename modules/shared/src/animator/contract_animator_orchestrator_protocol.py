# PURPOSE: Animator orchestrator contract (contract layer).
#
# Pure interface definition. A contract file MUST NOT import taxonomy symbols
# or define/implement functions. It only declares the protocol that the
# orchestrator (agent layer) is required to honor. Capabilities import the
# domain types they need from modules.shared.src...taxonomy_*, and helper
# functions from capabilities_animator_utils.

from typing import Protocol, runtime_checkable

from modules.shared.src.animator.contract_animator_state_protocol import (
    AnimatorProtocol,
)
from modules.shared.src.animator.contract_animate_brush_protocol import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.contract_animate_drag_port import (
    AnimateDragProtocol,
)
from modules.shared.src.animator.contract_generate_drag_path_port import (
    GenerateDragPathProtocol,
)


@runtime_checkable
class AnimatorOrchestratorProtocol(Protocol):
    """Contract the animator orchestrator must satisfy.

    The orchestrator coordinates brush/drag/path generation capabilities and
    produces a timeline. Implementations live in the agent layer.
    """

    def build_plan(self, *args, **kwargs) -> object:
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
