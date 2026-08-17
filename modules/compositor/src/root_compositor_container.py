"""Dependency-injection container for the six-capability compositor."""

from modules.compositor.src.agent_compositor_orchestrator import CompositorOrchestrator
from modules.compositor.src.capabilities_camera_projection import CameraProjectionCapability
from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.compositor.src.capabilities_ffmpeg_adapter import FFmpegVideoAdapter
from modules.compositor.src.capabilities_interaction_ui import SceneInteractionOverlayBuilder
from modules.compositor.src.capabilities_photoshop_ui import compose_photoshop_ui_frame
from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_technical_rendering import ModernGLSceneRenderer


def build_compositor_feature(
    video_port: FFmpegVideoAdapter | None = None,
) -> dict[str, object]:
    """Build one six-capability compositor graph for one video run."""
    video = video_port or FFmpegVideoAdapter()
    capabilities = {
        "canvas_mapping": CanvasMapping,
        "interaction_ui": SceneInteractionOverlayBuilder,
        "photoshop_ui": compose_photoshop_ui_frame,
        "design_mockup": DesignMockupBuilder,
        "camera_projection": CameraProjectionCapability,
        "technical_rendering": ModernGLSceneRenderer,
    }
    orchestrator = CompositorOrchestrator(video_port=video, capabilities=capabilities)
    return {"video": video, "capabilities": capabilities, "compositor_orchestrator": orchestrator}


class CompositorContainer:
    """Own the six capability bindings and one sequential orchestrator."""

    def __init__(self) -> None:
        self._video_port = FFmpegVideoAdapter()
        self._capabilities = {
            "canvas_mapping": CanvasMapping,
            "interaction_ui": SceneInteractionOverlayBuilder,
            "photoshop_ui": compose_photoshop_ui_frame,
            "design_mockup": DesignMockupBuilder,
            "camera_projection": CameraProjectionCapability,
            "technical_rendering": ModernGLSceneRenderer,
        }
        self._orchestrator = CompositorOrchestrator(
            video_port=self._video_port,
            capabilities=self._capabilities,
        )

    @property
    def orchestrator(self) -> CompositorOrchestrator:
        """Return the single agent orchestrator."""
        return self._orchestrator

    @property
    def video_port(self) -> FFmpegVideoAdapter:
        """Return the sequential FFmpeg adapter."""
        return self._video_port

    @property
    def capabilities(self) -> dict[str, object]:
        """Return the six capability bindings."""
        return dict(self._capabilities)
