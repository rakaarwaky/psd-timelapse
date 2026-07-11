# PURPOSE: Function type for drawing cursor UI overlays

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class DrawCursorUIFn(ABC):
    @abstractmethod
    def __call__(self, target: ImageBufferVO, x: ScalarVO, y: ScalarVO, r: ScalarVO) -> None: ...
