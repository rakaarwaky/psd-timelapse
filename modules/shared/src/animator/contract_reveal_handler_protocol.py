# PURPOSE: Reveal handler protocol (contract layer).

from abc import ABC, abstractmethod


class RevealHandlerProtocol(ABC):
    """Protocol for reveal handler capabilities."""

    @abstractmethod
    def configure_reveal_mask(self, mask, style) -> bool:
        ...

    @abstractmethod
    def validate_brush_config(self, tool, brush_type) -> bool:
        ...

    @abstractmethod
    def initialize_mask_data(self):
        ...
