# PURPOSE: Function type for applying reveal masks

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class RevealMaskFn(ABC):
    @abstractmethod
    def __call__(self, img: ImageBufferVO, progress: float) -> ImageBufferVO: ...
