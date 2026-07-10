# PURPOSE: Function type for brush cursor position lookup

from abc import ABC, abstractmethod, abstractmethod


class BrushCursorPosFn(ABC):
    @abstractmethod
    def __call__(
        self, w: float, h: float, progress: float
    ) -> tuple[float, float, float]: ...
