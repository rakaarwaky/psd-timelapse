"""Public aggregate contract for the Animator pipeline.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs live on the ``AnimatorCapabilitySeamProtocol`` seam
(``contract_animator_protocol.py``); the concrete orchestrator's
``execute`` dispatches on the request operation enum and delegates to
its own capability implementation.
"""

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorRequestVO,
    AnimatorResponseVO,
)


class AnimatorAggregate(ABC):
    """Single entry point over the Animator feature."""

    @abstractmethod
    def execute(
        self,
        request: AnimatorRequestVO,
    ) -> AnimatorResponseVO:
        """Run one requested Animator verb and return its response envelope."""
        ...


__all__ = ["AnimatorAggregate"]
