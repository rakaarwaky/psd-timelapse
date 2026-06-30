# PURPOSE: Function type for drawing cursor icons

from typing import Any, Protocol


class DrawCursorIconFn(Protocol):
    def __call__(self, target: Any, x: float, y: float, cursor_type: str) -> None: ...
