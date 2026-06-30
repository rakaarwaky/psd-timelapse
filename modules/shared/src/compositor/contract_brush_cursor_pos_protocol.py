# PURPOSE: Function type for brush cursor position lookup

from typing import Any, Protocol


class BrushCursorPosFn(Protocol):
    def __call__(
        self, w: float, h: float, progress: float
    ) -> tuple[float, float, float]: ...
