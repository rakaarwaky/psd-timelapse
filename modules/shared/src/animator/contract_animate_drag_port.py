# PURPOSE: Protocol for executing drag animation logic

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AnimateDragProtocol(Protocol):
    """Protocol for executing drag animation logic."""

    def __call__(self, *args: Any, **kwargs: Any) -> None: ...
