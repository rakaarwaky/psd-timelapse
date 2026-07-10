# PURPOSE: Function type for brush cursor position lookup

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO


class BrushCursorPosFn(ABC):
    @abstractmethod
    def __call__(
        self, w: ScalarVO, h: ScalarVO, progress: ScalarVO
    ) -> tuple[float, float, float]: ...
