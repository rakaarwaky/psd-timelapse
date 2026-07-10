# PURPOSE: Function type for drawing cursor icons

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class DrawCursorIconFn(ABC):
    @abstractmethod
    def __call__(self, target: ImageBufferVO, x: float, y: float, cursor_type: str) -> None: ...
