from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Compositor-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    BlendMode,
    ImageBufferVO,
    LayerCollectionVO,
    OverlayBufferVO,
    Resolution,
    ScalarVO,
    Vector2,
)
from ..common.taxonomy_base_vo import ToolType


class LayerCompositorPort(ABC):
    @abstractmethod
    def composite_layer(
        self,
        base: ImageBufferVO,
        layer: ImageBufferVO,
        blend_mode: BlendMode,
        opacity: ScalarVO,
    ) -> ImageBufferVO: ...


class CursorOverlayPort(ABC):
    @abstractmethod
    def render_cursor_overlay(
        self, image: ImageBufferVO, cursor_pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...


class UIRendererPort(ABC):
    @abstractmethod
    def render_cursor(
        self, image: ImageBufferVO, pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...
    @abstractmethod
    def render_overlay(self, image: ImageBufferVO, overlay: OverlayBufferVO) -> ImageBufferVO: ...


class CompositorPort(ABC):
    @abstractmethod
    def composite(self, layers: LayerCollectionVO, size: Resolution) -> ImageBufferVO: ...


class ImageProcessingPort(ABC):
    @abstractmethod
    def process(self, image: ImageBufferVO) -> ImageBufferVO: ...
