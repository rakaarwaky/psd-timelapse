"""Compositor debug aggregate.

One typed interface re-exposing the four visual-debug contracts, so the CLI
debug surface consumes a single aggregate instead of importing four compositor
protocols directly (AES201 row 9).

AES402: exactly one public ``execute`` entry point over the feature. The
per-verb verbs live on the capability-seam protocol
(``contract_compositor_debug_protocol.py``); the concrete implementation
``CompositorDebugAggregateImpl`` (in ``capabilities_compositor_debug.py``)
dispatches on the request operation enum and delegates to the capability
verbs it also implements.

The interface methods are abstract (``...`` bodies, no implementation). The
class is a nominal annotation target: it is never instantiated directly, and
its method carries no executable logic.
"""

from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_debug_vo import (
    CompositorDebugRequestVO,
    CompositorDebugResponseVO,
)


class CompositorDebugAggregate(ABC):
    """One typed interface for the compositor's visual-debug capabilities.

    The concrete ``CompositorDebugAggregateImpl``
    (in ``capabilities_compositor_debug``) implements ``execute``.
    The class is a type-annotation target and
    is never instantiated directly.
    """

    @abstractmethod
    def execute(
        self,
        request: CompositorDebugRequestVO,
    ) -> CompositorDebugResponseVO:
        """Run one requested compositor debug verb and return its response."""
        ...


__all__ = ["CompositorDebugAggregate"]
