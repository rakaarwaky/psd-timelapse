# PURPOSE: Function type for applying reveal masks

from typing import Any, Protocol


class RevealMaskFn(Protocol):
    def __call__(self, img: Any, progress: float) -> Any: ...
