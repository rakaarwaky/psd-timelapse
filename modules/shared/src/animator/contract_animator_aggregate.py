# PURPOSE: Animator aggregate (contract layer).

from abc import ABC, abstractmethod


class AnimatorAggregate(ABC):
    """Root aggregate for the animator bounded context.

    Aggregates the animator entity + its port collaborations behind a single
    entry point consumed by the agent/orchestrator layer.
    """

    @abstractmethod
    def orchestrate(self, *args, **kwargs):  # type: ignore[empty-body]
        ...
