# PURPOSE: Protocol for creating brush tool instances

from typing import Any, Protocol


class BrushToolFactoryProtocol(Protocol):
    """What the brush tool factory looks like to this module."""

    def __call__(self, bounds: Any) -> Any: ...
