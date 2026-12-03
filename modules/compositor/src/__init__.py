"""Compositor bounded context package.

Concrete adapters and capabilities are imported from their defining modules to
avoid importing optional UI capabilities when the video encoder is used.
"""

from .agent_compositor_orchestrator import CompositorOrchestrator
from .capabilities_camera_projection import CapabilitiesCameraProjection
from .capabilities_canvas_mapping import CapabilitiesCanvasMapping
from .capabilities_compositor_debug import CompositorDebugAggregateImpl
from .capabilities_compositor_frame_composition import (
    CapabilitiesCompositorFrameComposition,
)
from .capabilities_compositor_protocol import CompositorCapability
from .capabilities_compositor_run_planning import CapabilitiesCompositorRunPlanning
from .capabilities_compositor_scene_assembly import CapabilitiesCompositorSceneAssembly
from .capabilities_debug_inspection import CapabilitiesDebugInspection
from .capabilities_design_mockup import CapabilitiesDesignMockup
from .capabilities_interaction_ui import CapabilitiesInteractionUI
from .capabilities_photoshop_ui import CapabilitiesPhotoshopUI
from .contract_compositor_debug_protocol import ICompositorDebugProtocol
from .root_compositor_container import CompositorContainer
from .utility_brush_reveal import manifest_brush_progress, manifest_clip_progress

__all__: list[str] = [
    "CapabilitiesCameraProjection",
    "CapabilitiesCanvasMapping",
    "CapabilitiesCompositorFrameComposition",
    "CapabilitiesCompositorRunPlanning",
    "CapabilitiesCompositorSceneAssembly",
    "CapabilitiesDebugInspection",
    "CapabilitiesDesignMockup",
    "CapabilitiesInteractionUI",
    "CapabilitiesPhotoshopUI",
    "CompositorCapability",
    "CompositorContainer",
    "CompositorDebugAggregateImpl",
    "CompositorOrchestrator",
    "ICompositorDebugProtocol",
    "manifest_brush_progress",
    "manifest_clip_progress",
]
