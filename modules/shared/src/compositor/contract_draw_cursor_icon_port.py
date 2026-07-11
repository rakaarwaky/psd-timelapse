# PURPOSE: Function type for drawing cursor icons

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO, ScalarVO


class DrawCursorIconFn(ABC):
    @abstractmethod
    def __call__(self, target: ImageBufferVO, x: ScalarVO, y: ScalarVO, cursor_type: ScalarVO) -> None: ...
