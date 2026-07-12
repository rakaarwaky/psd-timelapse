# PURPOSE: Validation checker protocol (contract layer).

from abc import ABC, abstractmethod


class ValidationCheckerProtocol(ABC):
    """Protocol for validation checker capabilities."""

    @abstractmethod
    def validate_animator_config(self, config) -> bool:
        ...

    @abstractmethod
    def validate_layer_entity(self, layer) -> bool:
        ...
