"""Public aggregate contract for the Renderer pipeline.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs live on the capability-seam protocol
(``contract_renderer_protocol.py``); the concrete orchestrator's
``execute`` dispatches on the request operation enum and delegates to its
own capability implementation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from modules.shared.src.renderer.contract_frame_rasterizer_protocol import (
    IFrameRasterizerProtocol,
)
from modules.shared.src.renderer.contract_render_context_protocol import (
    IRenderContextProtocol,
)
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    ISurfaceManagerProtocol,
)
from modules.shared.src.renderer.contract_video_encoder_protocol import (
    IVideoEncoderProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    RendererRequestVO,
    RendererResponseVO,
)


@dataclass(frozen=True)
class RendererDependencies:
    """Wiring bundle of every collaborator one Renderer aggregate needs."""

    render_context: IRenderContextProtocol
    surface_manager: ISurfaceManagerProtocol
    frame_rasterizer: IFrameRasterizerProtocol
    video_encoder: IVideoEncoderProtocol


class RendererAggregate(ABC):
    """Single entry point over the Renderer feature."""

    @abstractmethod
    def execute(
        self,
        request: RendererRequestVO,
    ) -> RendererResponseVO:
        """Run one requested Renderer verb and return its response envelope."""
        ...


__all__ = ["RendererAggregate", "RendererDependencies"]
