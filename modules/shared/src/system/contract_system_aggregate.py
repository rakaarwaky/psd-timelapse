"""Public aggregate contract for the local P0 System controller.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs live on the capability-seam protocol
(``contract_system_protocol.py``); the concrete orchestrator's ``execute``
dispatches on the request operation enum and delegates to its own
capability implementation.
"""

from abc import ABC, abstractmethod

from modules.shared.src.system.taxonomy_system_vo import (
    SystemRequestVO,
    SystemResponseVO,
)


class SystemAggregate(ABC):
    """Single entry point over the local P0 System controller feature."""

    @abstractmethod
    def execute(
        self,
        request: SystemRequestVO,
    ) -> SystemResponseVO:
        """Run one requested System verb and return its response envelope."""
        ...


__all__ = ["SystemAggregate"]
