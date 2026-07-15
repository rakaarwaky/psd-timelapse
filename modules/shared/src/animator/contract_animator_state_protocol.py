# PURPOSE: Shared animator state protocol for cross-feature use

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, AnimationAction, LayerState


class AnimatorProtocol(ABC):
    """Outbound port for animation controller state operations."""

    @abstractmethod
    def update(self, action: AnimationAction | None, progress: ScalarVO) -> None: ...

    @abstractmethod
    def get_layer_state(self, layer_id: ScalarVO) -> LayerState: ...
