"""
Module: _04_rendering/rendering_protocol.py

Tujuan:
    Contract Definition untuk Rendering: Eksekusi visualisasi frame menjadi file media (Rendering).

Masalah:
    Dibutuhkan pemisahan antara definisi interface dan implementasi logic.

Solusi:
    Mendefinisikan protokol (interface) yang harus dipatuhi oleh layanan dalam sub-modul Rendering.
"""

from __future__ import annotations

from types import SimpleNamespace

import src.core._01_taxonomy._02_entities._02_asset.entity as _asset_entity_stub  # noqa: F401 (empty stub, coverage)
import src.core._01_taxonomy._05_contracts._04_specs.renderable as _renderable_stub  # noqa: F401 (empty stub, coverage)
import src.core._01_taxonomy._07_dtos._01_psd.validation as _validation_stub  # noqa: F401 (empty stub, coverage)
from src.core._01_taxonomy._01_value_objects._00_primitives.file_path import (
    FilePath,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
    ValidationReport,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    Err,
    Ok,
    ResultBox,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Point2D,
)
from src.core._01_taxonomy._01_value_objects._01_geometry import (
    Alignment,
    AnchorPoint,
    Angle,
    LayoutDirection,
    PixelDimension,
    Rect2D,
    Scale2D,
    Size,
    Speed,
    Transform2D,
    Vector2D,
    rect,
)
from src.core._01_taxonomy._01_value_objects._02_visual import (
    BlendMode,
    Color,
    Opacity,
    RenderPass,
    RenderPassType,
)

# === Auto-added: Missing taxonomy imports for protocol enforcement ===
from src.core._01_taxonomy._01_value_objects._02_visual.render_pass import (
    PipelinePassType,
)
from src.core._01_taxonomy._01_value_objects._02_visual.resolution_value import (
    KNOWN_RESOLUTIONS,
    MAGIC_720,
    MAGIC_1080,
    Resolution,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.compositor_value import (
    CompositeFrame,
    CompositeLayer,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.coordinate import (
    SpatialCoordinate,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    SpatialDimension,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    Viewport as ViewportEntity,
)
from src.core._01_taxonomy._01_value_objects._04_temporal import (
    Duration,
    EasingCurve,
    EasingType,
    FrameRate,
    SequencingStrategy,
)
from src.core._01_taxonomy._01_value_objects._05_psd.renderable_requirements import (
    CameraType,
    TimelineCapability,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.render_context import (
    RenderContext,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.compositor_manifest_value import (
    CompositorManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.layer_manifest_value import (
    LayerManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.render_manifest_value import (
    RenderLayerManifest,
    RenderManifest,
)
from src.core._01_taxonomy._01_value_objects._09_animation import (
    RenderFrame,
    RenderState,
)
from src.core._01_taxonomy._01_value_objects._09_animation.brush_cursor_data import (
    BrushCursorData,
)
from src.core._01_taxonomy._01_value_objects._10_config import (
    EngineProgress,
    EngineState,
    LayerRenderConfig,
    OutputConfig,
    ProducerConfig,
    RenderConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.codec_presets import (
    CODEC_PRESETS,
)
from src.core._01_taxonomy._01_value_objects._10_config.media_output_path import (
    MediaOutputPath,
)
from src.core._01_taxonomy._01_value_objects._10_config.pipeline_config import (
    PipelineConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.pipeline_state import (
    PipelineProgress,
    PipelineState,
    ProgressCallback,
)
from src.core._01_taxonomy._01_value_objects._10_config.render_orchestrator_config import (
    RenderOrchestratorConfig,
)
from src.core._01_taxonomy._01_value_objects._11_statistics.pipeline_statistics import (
    PipelineStatistics,
)
from src.core._01_taxonomy._01_value_objects._14_rendering.composite_data import (
    CompositeConfig,
)
from src.core._01_taxonomy._01_value_objects._14_rendering.loop_data import (
    RenderLoopContext,
    RenderLoopState,
)
from src.core._01_taxonomy._01_value_objects._14_rendering.pipeline_config import (
    RenderPipelineSpec,
    RenderPortStatus,
)
from src.core._01_taxonomy._01_value_objects._14_rendering.preflight_constants import (
    CHECK_ANIMATOR_FACTORY,
    CHECK_COMPOSITOR_FACTORY,
    CHECK_PSD_PORT,
    CHECK_RENDERER_PORT,
    CHECK_VIDEO_PORT,
    CHECK_WORLD,
    STATUS_NOT_CALLABLE,
    STATUS_NOT_LOADED,
)
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity
from src.core._01_taxonomy._02_entities._04_camera import CameraEntity
from src.core._01_taxonomy._02_entities._06_animator import (
    AnimatorEntity,
    AnimatorEntityBase,
)
from src.core._01_taxonomy._02_entities._07_render import (
    OutputSpec,
    QualitySettings,
    RenderConfigEntityBase,
    RenderQualitySettings,
)
from src.core._01_taxonomy._03_aggregates._00_world import (
    WorldAggregate as WorldEntity,
)
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate,
)
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate as TimelineEntity,
)
from src.core._01_taxonomy._04_events._05_render.render_events import (
    RenderEvent,
    RenderJobCompletedEvent,
    RenderJobFailedEvent,
    RenderProgressEvent,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositing_backend import (
    CompositingBackend,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.cursor_overlay_port import (
    CursorOverlayPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_library_port import (
    ImageLibraryPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort as GraphicsImageProcessingPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.layer_compositor_port import (
    LayerCompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.overlay_port import (
    CursorOverlay,
    CursorType,
    NullOverlay,
    OverlayAlignment,
    OverlayPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.render_strategy_protocol import (
    RenderStrategyProtocol,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.renderer_port import (
    RendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.math.array_math_port import (
    ArrayMathPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.exr_export_port import (
    ExrCompression,
    ExrExportPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdLayerInfo,
    PsdReaderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import (
    VideoPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.primary.frame_output_port import (
    FrameData,
    FrameOutputPort,
    OutputFormat,
)
from src.core._01_taxonomy._05_contracts._01_ports.primary.render_orchestrator_port import (
    RenderOrchestratorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.file_system_port import (
    FileSystemPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.media_output_port import (
    MediaOutputPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import (
    LoggerPort,
    NullLogger,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import (
    DomainEvent,
    NotificationPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.random_port import (
    RandomPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import (
    TimePort,
)
from src.core._01_taxonomy._05_contracts._01_ports.ui.ui_renderer_port import (
    UIRendererPort,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_renderer import (
    Renderer,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_renderer import (
    Renderer as RenderingProtocolContract,
)
from src.core._01_taxonomy._05_contracts._03_protocols.animator_protocol import (
    AnimatorProtocol,
)
from src.core._01_taxonomy._05_contracts._04_specs.deterministic_bound import (
    DeterministicBoundGuard,
    RenderLoopConfig,
)
from src.core._01_taxonomy._07_dtos._02_render.config import (
    CodecConfig,
    RenderConfigDTO,
    RenderQuality,
)
from src.core._01_taxonomy._07_dtos._02_render.request import (
    RenderRequestDTO,
)
from src.core._02_capabilities._02_animator._03_generators.iterate_layer_states import (
    iterate_layer_states,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositorProtocol,
)
from src.core._02_capabilities._05_system.null_notifier import NullNotifier

TAXONOMY_STATUS = {
    "RenderMode": "RESERVED",
    "RenderConfig": "RESERVED",
    "OutputConfig": "RESERVED",
    "CHECK_RENDERER_PORT": "RESERVED",
    "GpuRendererPort": "RESERVED",
    "VideoPort": "RESERVED",
    "MediaOutputConfig": "RESERVED",
    "MediaOutputPath": "RESERVED",
    "PipelineConfig": "RESERVED",
    "PipelineState": "RESERVED",
    "PipelineStep": "RESERVED",
    "EngineState": "RESERVED",
    "ProducerConfig": "RESERVED",
    "CompositorConfig": "RESERVED",
    "DirectorProfile": "RESERVED",
    "LayerRenderConfig": "RESERVED",
    "ViewportConfig": "RESERVED",
    "MemoryLimit": "RESERVED",
    "WorkerCount": "RESERVED",
    "RenderManifest": "RESERVED",
    "LayerManifest": "RESERVED",
    "RenderableRequirements": "RESERVED",
    "PsdMandate": "RESERVED",
    "PsdIntegrityConstraints": "RESERVED",
    "FrameRate": "ACTIVE",
    "Duration": "ACTIVE",
    "Timestamp": "RESERVED",
    "TimeLimitPolicy": "RESERVED",
    "TimeoutException": "RESERVED",
}

TAXONOMY_STATUS_REASON = {
    "RenderMode": "Required for future render mode selection strategies.",
    "RenderConfig": "Required for future render configuration management.",
    "OutputConfig": "Required for future output format configuration.",
    "CHECK_RENDERER_PORT": "Preflight key disiapkan untuk validasi wiring renderer port.",
    "GpuRendererPort": "Required for future GPU rendering implementations.",
    "VideoPort": "Required for future video encoding/decoding integrations.",
    "MediaOutputConfig": "Required for future media output path management.",
    "MediaOutputPath": "Required for future media file organization.",
    "PipelineConfig": "Required for future pipeline stage configuration.",
    "PipelineState": "Required for future pipeline state tracking.",
    "PipelineStep": "Required for future pipeline step definitions.",
    "EngineState": "Required for future rendering engine state management.",
    "ProducerConfig": "Required for future producer engine configuration.",
    "CompositorConfig": "Required for future compositor configuration.",
    "DirectorProfile": "Required for future director style configuration.",
    "LayerRenderConfig": "Required for future per-layer render settings.",
    "ViewportConfig": "Required for future viewport dimension configuration.",
    "MemoryLimit": "Required for future memory constraint management.",
    "WorkerCount": "Required for future parallel worker configuration.",
    "RenderManifest": "Required for future render job manifest tracking.",
    "LayerManifest": "Required for future layer-specific manifest entries.",
    "RenderableRequirements": "Required for future render requirement validation.",
    "PsdMandate": "Required for future PSD processing mandates.",
    "PsdIntegrityConstraints": "Required for future PSD validation rules.",
    "FrameRate": "Currently used in scripting for frame rate calculations and conversions.",
    "Duration": "Currently used in scripting for duration-based operations.",
    "Timestamp": "Required for future timestamp-based logging.",
    "TimeLimitPolicy": "Required for future time-bounded operations.",
    "TimeoutException": "Required for future timeout error handling.",
}


def RenderingProtocol(*args, **kwargs):
    """Classless compatibility factory for protocol namespace."""
    _obj = SimpleNamespace(_capability_name="RenderingProtocol")
    _obj.contract = RenderingProtocolContract
    return _obj


Viewport = ViewportEntity
WorldAggregate = WorldEntity


__all__ = [
    # Reporting & Results
    "ModuleValidationReport",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "ValidationReport",
    "ResultBox",
    "Ok",
    "Err",
    "CHECK_PSD_PORT",
    "CHECK_RENDERER_PORT",
    "CHECK_VIDEO_PORT",
    "CHECK_ANIMATOR_FACTORY",
    "CHECK_COMPOSITOR_FACTORY",
    "CHECK_WORLD",
    "STATUS_NOT_LOADED",
    "STATUS_NOT_CALLABLE",
    "PipelineStatistics",
    "OutputSpec",
    # Visual
    "BlendMode",
    "Color",
    "Opacity",
    "RenderPass",
    "RenderPassType",
    "PipelinePassType",
    "Resolution",
    "KNOWN_RESOLUTIONS",
    "MAGIC_1080",
    "MAGIC_720",
    "CameraType",
    "TimelineCapability",
    "CompositeFrame",
    "CompositeLayer",
    "SpatialCoordinate",
    # Geometry
    "Alignment",
    "AnchorPoint",
    "Angle",
    "PixelDimension",
    "Rect2D",
    "rect",
    "Scale2D",
    "Size",
    "Speed",
    "Transform2D",
    "Vector2D",
    "Point2D",
    "LayoutDirection",
    # Temporal
    "Duration",
    "FrameRate",
    "EasingCurve",
    "EasingType",
    "SequencingStrategy",
    # Config
    "RenderConfig",
    "EngineState",
    "EngineProgress",
    "LayerRenderConfig",
    "OutputConfig",
    "ProducerConfig",
    "PipelineConfig",
    "CODEC_PRESETS",
    "PipelineProgress",
    "PipelineState",
    "ProgressCallback",
    "MediaOutputPath",
    "RenderOrchestratorConfig",
    # Animation
    "RenderFrame",
    "RenderState",
    "BrushCursorData",
    "DeterministicBoundGuard",
    "RenderLoopConfig",
    # Timeline & Manifest
    "TimelineEntity",
    "TimelineAggregate",
    "LayerManifest",
    "CompositorManifest",
    "RenderLayerManifest",
    "RenderManifest",
    "FilePath",
    # Events
    "RenderEvent",
    "RenderJobCompletedEvent",
    "RenderJobFailedEvent",
    "RenderProgressEvent",
    # Entities
    "LayerEntity",
    "CameraEntity",
    "AnimatorEntity",
    "AnimatorEntityBase",
    "Viewport",
    "ViewportEntity",
    "SpatialDimension",
    "WorldAggregate",
    "WorldEntity",
    "WorldId",
    "RenderConfigEntityBase",
    "RenderQualitySettings",
    "QualitySettings",
    # DTOs
    "CodecConfig",
    "RenderConfigDTO",
    "RenderQuality",
    "RenderContext",
    "RenderRequestDTO",
    "Renderer",
    # Ports - Graphics
    "CompositingBackend",
    "LayerCompositorPort",
    "CompositorPort",
    "GpuRendererPort",
    "ImageLibraryPort",
    "GraphicsImageProcessingPort",
    "ImageProcessingPort",
    "NullOverlay",
    "CursorType",
    "OverlayAlignment",
    "OverlayPort",
    "CursorOverlay",
    "CursorOverlayPort",
    "RenderStrategyProtocol",
    "RendererPort",
    "AnimatorProtocol",
    "iterate_layer_states",
    "CompositorProtocol",
    # Ports - Media
    "VideoPort",
    "PsdReaderPort",
    "PsdLayerInfo",
    # Ports - System
    "LoggerPort",
    "NullLogger",
    "DomainEvent",
    "NotificationPort",
    "NullNotifier",
    "FileSystemPort",
    "RandomPort",
    "TimePort",
    # Ports - UI
    "UIRendererPort",
    # Ports - Other
    "ArrayMathPort",
    "ExrCompression",
    "ExrExportPort",
    "FrameOutputPort",
    "OutputFormat",
    # Ports - Inter-Capability
    "MediaOutputPort",
    "RenderOrchestratorPort",
    # Render Pipeline VOs
    "RenderPortStatus",
    "RenderPipelineSpec",
    "CompositeConfig",
    "RenderLoopContext",
    "RenderLoopState",
    "FrameData",
]
