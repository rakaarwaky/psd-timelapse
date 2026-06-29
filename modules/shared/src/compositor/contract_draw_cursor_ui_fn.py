# PURPOSE: Function type for drawing cursor UI overlays

from typing import Any, Protocol


class DrawCursorUIFn(Protocol):
    def __call__(self, target: Any, x: float, y: float, r: float) -> None: ...
