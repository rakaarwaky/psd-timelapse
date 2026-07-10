# PURPOSE: Shared animator state protocol for cross-feature use

from abc import ABC, abstractmethod, abstractmethod


class AnimatorProtocol(ABC):
    """Outbound port for animation controller state operations."""

    @abstractmethod
    def update(self, action: object | None, progress: float) -> None: ...

    @abstractmethod
    def get_layer_state(self, layer_id: str) -> object: ...
