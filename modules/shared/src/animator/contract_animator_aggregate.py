# PURPOSE: Animator aggregate (contract layer).

from abc import ABC, abstractmethod

from .taxonomy_animator_domain_vo import AnimatorEntity


class AnimatorAggregate(ABC):
    """Root aggregate for the animator bounded context.

    Aggregates the animator entity + its port collaborations behind a single
    entry point consumed by the agent/orchestrator layer.
    """

    @abstractmethod
    def orchestrate(self, animator: AnimatorEntity, *args, **kwargs):
        ...
