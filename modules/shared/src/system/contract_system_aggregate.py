"""Public aggregate contract for the local P0 System controller.

AES402: exactly one public ``execute`` entry point over the feature.
Consumers pass a ``SystemRequestVO`` and receive a ``SystemResponseVO``;
the agent behind this aggregate dispatches to the rich protocol classes
in ``contract_system_protocol.py``.
"""

from abc import ABC, abstractmethod

from modules.shared.src.system.taxonomy_system_vo import (
    SystemRequestVO,
    SystemResponseVO,
)


class ISystemAggregate(ABC):
    """Single entry point over the System feature."""

    @abstractmethod
    def execute(self, request: SystemRequestVO) -> SystemResponseVO:
        """Run the requested operation and return its response envelope."""
        ...


__all__ = ["ISystemAggregate"]

_layer_symbols = {"ISystemAggregate": ISystemAggregate}
