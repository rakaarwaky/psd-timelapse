"""Public aggregate contract for the production Scripting pipeline.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs live on the capability-seam protocol
(``contract_scripting_protocol.py``); the concrete orchestrator's
``execute`` dispatches on the request operation enum and delegates to its
own capability implementation.
"""

from abc import ABC, abstractmethod

from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ScriptingRequestVO,
    ScriptingResponseVO,
)


class ScriptingAggregate(ABC):
    """Single entry point over the Scripting feature."""

    @abstractmethod
    def execute(
        self,
        request: ScriptingRequestVO,
    ) -> ScriptingResponseVO:
        """Run one requested Scripting verb and return its response envelope."""
        ...


__all__ = ["ScriptingAggregate"]
