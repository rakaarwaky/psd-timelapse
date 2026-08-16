"""
Purpose: DI container that wires all compositor module dependencies together.
"""

from modules.compositor.src.agent_compositor_orchestrator import CompositorOrchestrator
from modules.shared.src.compositor.contract_compositor_aggregate import CompositorAggregate
from modules.compositor.src.capabilities_ffmpeg_adapter import FFmpegVideoAdapter
from modules.compositor.src.capabilities_pillow_image import Adapter_Pillow_Image
from modules.compositor.src.capabilities_pillow_ui import AdapterPillowUI
from modules.compositor.src.capabilities_frame_composer import FrameComposer
from modules.compositor.src.capabilities_cursor_overlay import CursorRenderer
from modules.compositor.src.capabilities_cpu_render_executor import CPURenderExecutor
from modules.compositor.src.capabilities_coordinate_mapper import CoordinateMapper
from modules.compositor.src.capabilities_render_strategy import RenderStrategy
from modules.compositor.src.capabilities_render_pipeline import RenderPipeline


def build_compositor_orchestrator(video_port: FFmpegVideoAdapter) -> CompositorOrchestrator:
    """Build the compositor orchestrator with its video port injected."""
    orchestrator = CompositorOrchestrator(video_port=video_port)
    if not isinstance(orchestrator, CompositorAggregate):
        raise TypeError("CompositorOrchestrator must implement CompositorAggregate")
    return orchestrator


def build_compositor_feature(
    video_port: FFmpegVideoAdapter | None = None,
) -> dict[str, object]:
    """Build the compositor feature graph and expose its orchestrator."""
    video = video_port or FFmpegVideoAdapter()
    compositor_orchestrator = build_compositor_orchestrator(video)
    return {"video": video, "compositor_orchestrator": compositor_orchestrator}


class CompositorContainer:
    """DI container for the compositor module.

    Wires infrastructure adapters and capability protocols
    into the CompositorOrchestrator orchestrator.
    """

    def __init__(self):
        # Infrastructure (ports)
        self._video_port = FFmpegVideoAdapter()
        self._image_processor = Adapter_Pillow_Image()
        self._ui_renderer = AdapterPillowUI()

        # Capabilities (protocols) — stateless, injected as classes
        self._frame_composer = FrameComposer
        self._cursor_renderer = CursorRenderer
        self._cpu_render_executor = CPURenderExecutor
        self._coordinate_mapper = CoordinateMapper
        self._render_strategy = RenderStrategy
        self._render_pipeline = RenderPipeline

        # Agent orchestrator
        self._orchestrator = build_compositor_orchestrator(self._video_port)

        # Wire capabilities into orchestrator
        self._orchestrator.wire(
            infra={},
            viewport_composer=self._frame_composer,
            psd_content_composer=self._frame_composer,
            layer_retrieval_service=lambda: self._frame_composer,
        )

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def video_port(self):
        return self._video_port

    @property
    def image_processor(self):
        return self._image_processor

    @property
    def ui_renderer(self):
        return self._ui_renderer

    @property
    def frame_composer(self):
        return self._frame_composer

    @property
    def cursor_renderer(self):
        return self._cursor_renderer

    @property
    def cpu_render_executor(self):
        return self._cpu_render_executor
