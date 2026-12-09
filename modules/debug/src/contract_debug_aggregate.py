"""Debug aggregate.

One typed interface re-exposing the visual-debug contracts, so the CLI
debug surface consumes a single aggregate instead of importing multiple
debug protocols directly (AES201 row 9).

AES402: exactly one public ``execute`` entry point over the feature. The
per-verb verbs live on the capability-seam protocol
(``contract_debug_protocol.py``); the concrete implementation
``DebugAggregateImpl`` (in ``capabilities_debug_composition.py``)
dispatches on the request operation enum and delegates to the capability
verbs it also implements.

The interface methods are abstract (``...`` bodies, no implementation). The
class is a nominal annotation target: it is never instantiated directly, and
its method carries no executable logic.
"""

from abc import ABC, abstractmethod

from modules.debug.src.taxonomy_debug_vo import (
    DebugRequestVO,
    DebugResponseVO,
)


class DebugAggregate(ABC):
    """One typed interface for the visual-debug capabilities.

    The concrete ``DebugAggregateImpl``
    (in ``capabilities_debug_composition``) implements ``execute``.
    The class is a type-annotation target and
    is never instantiated directly.
    """

    @abstractmethod
    def execute(
        self,
        request: DebugRequestVO,
    ) -> DebugResponseVO:
        """Run one requested debug verb and return its response."""
        ...


__all__ = ["DebugAggregate"]
