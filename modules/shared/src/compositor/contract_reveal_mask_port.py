# PURPOSE: Function type for applying reveal masks

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO, ScalarVO


class RevealMaskFn(ABC):
    @abstractmethod
    def __call__(self, img: ImageBufferVO, progress: ScalarVO) -> ImageBufferVO: ...
