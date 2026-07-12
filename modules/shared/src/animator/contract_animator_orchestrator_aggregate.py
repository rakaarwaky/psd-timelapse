# PURPOSE: Animator orchestrator contract (shared contract layer).
#
# Pure interface definition using ABC. Agent implements this contract.

from abc import ABC, abstractmethod

from .taxonomy_animator_domain_vo import AnimationPlan


class AnimatorOrchestratorAggregate(ABC):
    """Contract the animator orchestrator must satisfy.

    The orchestrator coordinates brush/drag/path generation capabilities and
    produces a timeline. Implementations live in the agent layer.
    """

    @abstractmethod
    def build_plan(self, *args, **kwargs) -> AnimationPlan:
        """Build an animation plan from intent."""
        ...

    @abstractmethod
    def calculate_timeline(self, *args, **kwargs) -> object:
        """Transform a plan into a timeline aggregate."""
        ...

    @abstractmethod
    def run_brush(self, *args, **kwargs) -> object:
        """Execute a brush reveal sequence."""
        ...

    @abstractmethod
    def run_drag(self, *args, **kwargs) -> object:
        """Execute a drag motion sequence."""
        ...
