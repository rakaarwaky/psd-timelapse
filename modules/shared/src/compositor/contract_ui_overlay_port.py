# PURPOSE: Port for UI overlay rendering

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO, ScalarVO


class UIOverlayProtocol(ABC):
    """Outbound port for UI overlay rendering operations."""

    @abstractmethod
    def draw_toolbar(
        self, frame: ImageBufferVO, image_processor: ImageBufferVO, active_tool: ScalarVO = ScalarVO("move")
    ) -> ImageBufferVO:
        """Draw side toolbars on the frame."""
        ...

    @abstractmethod
    def draw_layers_panel(
        self, frame: ImageBufferVO, image_processor: ImageBufferVO, layers: list[ImageBufferVO], active_layer_idx: ScalarVO
    ) -> ImageBufferVO:
        """Draw the layers panel on the frame."""
        ...

    @abstractmethod
    def draw_header(self, frame: ImageBufferVO, image_processor: ImageBufferVO, project_name: ScalarVO) -> ImageBufferVO:
        """Draw the application header/top bar."""
        ...
