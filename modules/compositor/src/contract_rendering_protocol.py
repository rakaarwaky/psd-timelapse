"""
Purpose: Contract types for compositor module — re-exports from taxonomy and shared modules.

Only imports types that are actually used by compositor files.
"""

from __future__ import annotations

from typing import Any

# ── Types used by compositor module ──────────────────────────────────

# From shared compositor taxonomy
from modules.shared.src.animator.taxonomy_animator_domain_vo import BrushCursorData
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorOverlay, CursorType

# From shared common
from modules.shared.src.common.taxonomy_common_vo import Vector2

# Spatial types used by viewport/coordinate code
from modules.shared.src.animator.taxonomy_animator_domain_vo import SpatialCoordinate, SpatialDimension

# Viewport type
from modules.shared.src.compositor.taxonomy_compositor_visual_vo import Viewport

# ── Protocol types used by agent/capabilities ────────────────────────

# Ports (from shared contract)
from modules.shared.src.common.contract_adapter_port import (
    ImageProcessingPort,
    CompositingBackend,
)

# Agent protocols (from shared contract)
from modules.shared.src.compositor.contract_compositor_protocol import Compositor


# ── Shims for backward compatibility ────────────────────────────────

# Types that were in old protocol but not directly used — kept as Any aliases
# for any code that might reference them via protocol imports
PsdReaderPort = Any
RendererPort = Any
VideoPort = Any
GpuRendererPort = Any
CompositorPort = Any
LayerCompositorPort = Any
CursorOverlayPort = Any
RenderStrategyProtocol = Any
MediaOutputPort = Any
MediaOutputPath = Any
NotificationPort = Any
LoggerPort = Any
TimePort = Any
RandomPort = Any
FileSystemPort = Any
DomainEvent = Any
EngineProgress = Any
EngineState = Any
RenderConfig = Any
RenderContext = Any
RenderFrame = Any
CompositeConfig = Any
SequencingStrategy = Any
TimelineEntity = Any
WorldEntity = Any
CameraEntity = Any
SpatialCoordinate = SpatialCoordinate
SpatialDimension = SpatialDimension
Viewport = Viewport
BrushCursorData = BrushCursorData
CursorOverlay = CursorOverlay
CursorType = CursorType
Vector2 = Vector2
Compositor = Compositor
ImageProcessingPort = ImageProcessingPort
CompositingBackend = CompositingBackend
NullNotifier = Any
NullLogger = Any
PipelineState = Any

__all__ = [
    "BrushCursorData", "CursorOverlay", "CursorType", "Vector2",
    "SpatialCoordinate", "SpatialDimension", "Viewport",
    "Compositor", "ImageProcessingPort", "CompositingBackend",
    "PsdReaderPort", "RendererPort", "VideoPort", "GpuRendererPort",
    "CompositorPort", "LayerCompositorPort", "CursorOverlayPort",
    "RenderStrategyProtocol", "MediaOutputPort", "MediaOutputPath",
    "NotificationPort", "LoggerPort", "TimePort", "RandomPort",
    "FileSystemPort", "DomainEvent", "EngineProgress", "EngineState",
    "RenderConfig", "RenderContext", "RenderFrame", "CompositeConfig",
    "SequencingStrategy", "TimelineEntity", "WorldEntity", "CameraEntity",
    "NullNotifier", "NullLogger", "PipelineState",
]
