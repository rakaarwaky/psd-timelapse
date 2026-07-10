# PURPOSE: Protocol for executing brush animation logic

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AnimateBrushProtocol(Protocol):
    """Protocol for executing brush animation logic."""

    def __call__(self, *args: Any, **kwargs: Any) -> None: ...
