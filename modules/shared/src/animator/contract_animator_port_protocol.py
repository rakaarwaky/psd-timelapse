# PURPOSE: Shared animator port protocol for cross-feature use

from typing import Any, Protocol


class AnimatorProtocol(Protocol):
    """Protocol for Animation Controller."""

    def update(self, action: Any | None, progress: float) -> None: ...
    def get_layer_state(self, layer_id: str) -> Any: ...
