"""Dependency-injection container and root execution pipeline for the compositor module."""

import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.agent_compositor_orchestrator import CompositorOrchestrator, VideoRunRequest
from modules.compositor.src.capabilities_camera_projection import CameraProjectionCapability
from modules.compositor.src.capabilities_canvas_mapping import CapabilitiesCanvasMapping
from modules.shared.src.compositor.taxonomy_compositor_vo import CanvasRect
from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.capabilities_frame_composer import FrameComposer
from modules.compositor.src.capabilities_interaction_ui import (
    CapabilitiesInteractionUI,
)
from modules.compositor.src.capabilities_photoshop_ui import (
    compose_photoshop_ui_frame,
    photoshop_document_rect,
    photoshop_safe_area_geometry,
    prepare_photoshop_ui_shell,
)
from modules.compositor.src.capabilities_technical_rendering import (
    FFmpegVideoAdapter,
    CapabilitiesTechnicalRendering,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.compositor import (
    CameraProjectionProtocol,
    CanvasMappingProtocol,
    DesignMockupProtocol,
    InteractionUIProtocol,
    PhotoshopUIProtocol,
    TechnicalRenderingProtocol,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)


def build_compositor_feature(
    video_port: FFmpegVideoAdapter | None = None,
) -> dict[str, object]:
    """Build one six-capability compositor graph for one video run."""
    video = video_port or FFmpegVideoAdapter()
    canvas_mapping = CapabilitiesCanvasMapping()
    camera_projection = CameraProjectionCapability()
    capabilities = {
        "canvas_mapping": canvas_mapping,
        "interaction_ui": CapabilitiesInteractionUI(canvas_mapping=canvas_mapping),
        "photoshop_ui": compose_photoshop_ui_frame,
        "design_mockup": CapabilitiesDesignMockup(canvas_mapping=canvas_mapping, camera_projection=camera_projection),
        "camera_projection": camera_projection,
        "technical_rendering": CapabilitiesTechnicalRendering,
    }
    orchestrator = CompositorOrchestrator(video_port=video, capabilities=capabilities)
    return {"video": video, "capabilities": capabilities, "compositor_orchestrator": orchestrator}


class CompositorContainer:
    """Own the six capability bindings and one sequential orchestrator."""

    def __init__(self) -> None:
        self._video_port = FFmpegVideoAdapter()
        canvas_mapping = CapabilitiesCanvasMapping()
        camera_projection = CameraProjectionCapability()
        self._capabilities = {
            "canvas_mapping": canvas_mapping,
            "interaction_ui": CapabilitiesInteractionUI(canvas_mapping=canvas_mapping),
            "photoshop_ui": compose_photoshop_ui_frame,
            "design_mockup": CapabilitiesDesignMockup(canvas_mapping=canvas_mapping, camera_projection=camera_projection),
            "camera_projection": camera_projection,
            "technical_rendering": CapabilitiesTechnicalRendering,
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


