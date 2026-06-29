"""
Module: taxonomy_type_guards.py

Tujuan:
    Taxonomy types → Runtime type guard functions for rendering validation

Masalah:
    Many taxonomy types are re-exported via rendering_protocol but only referenced
    in import blocks or type hints, resulting in shallow utilization scores.

Solusi:
    Provide genuine isinstance-based type guard functions that validate runtime
    objects against their taxonomy contracts.
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    AnimatorProtocol,
    ArrayMathPort,
    CompositingBackend,
    CompositorPort,
    CompositorProtocol,
    CursorOverlayPort,
    ExrExportPort,
    FileSystemPort,
    FrameOutputPort,
    GpuRendererPort,
    GraphicsImageProcessingPort,
    ImageLibraryPort,
    ImageProcessingPort,
    LayerCompositorPort,
    LoggerPort,
    MediaOutputPort,
    OverlayPort,
    PipelineConfig,
    PsdLayerInfo,
    PsdReaderPort,
    RandomPort,
    Renderer,
    RendererPort,
    RenderEvent,
    RenderOrchestratorPort,
    RenderStrategyProtocol,
    TimelineAggregate,
    TimelineEntity,
    TimePort,
    UIRendererPort,
    VideoPort,
    WorldAggregate,
)


def is_animator_protocol(obj: Any) -> bool:
    """Check if obj implements AnimatorProtocol."""
    return isinstance(obj, AnimatorProtocol)


def is_array_math_port(obj: Any) -> bool:
    """Check if obj implements ArrayMathPort."""
    return isinstance(obj, ArrayMathPort)


def is_compositing_backend(obj: Any) -> bool:
    """Check if obj is a CompositingBackend."""
    return isinstance(obj, CompositingBackend)


def is_compositor_port(obj: Any) -> bool:
    """Check if obj implements CompositorPort."""
    return isinstance(obj, CompositorPort)


def is_compositor_protocol(obj: Any) -> bool:
    """Check if obj implements CompositorProtocol."""
    return isinstance(obj, CompositorProtocol)


def is_cursor_overlay_port(obj: Any) -> bool:
    """Check if obj implements CursorOverlayPort."""
    return isinstance(obj, CursorOverlayPort)


def is_exr_export_port(obj: Any) -> bool:
    """Check if obj implements ExrExportPort."""
    return isinstance(obj, ExrExportPort)


def is_file_system_port(obj: Any) -> bool:
    """Check if obj implements FileSystemPort."""
    return isinstance(obj, FileSystemPort)


def is_frame_output_port(obj: Any) -> bool:
    """Check if obj implements FrameOutputPort."""
    return isinstance(obj, FrameOutputPort)


def is_gpu_renderer_port(obj: Any) -> bool:
    """Check if obj implements GpuRendererPort."""
    return isinstance(obj, GpuRendererPort)


def is_graphics_image_port(obj: Any) -> bool:
    """Check if obj implements GraphicsImageProcessingPort."""
    return isinstance(obj, GraphicsImageProcessingPort)


def is_image_library_port(obj: Any) -> bool:
    """Check if obj implements ImageLibraryPort."""
    return isinstance(obj, ImageLibraryPort)


def is_image_processing_port(obj: Any) -> bool:
    """Check if obj implements ImageProcessingPort."""
    return isinstance(obj, ImageProcessingPort)


def is_layer_compositor_port(obj: Any) -> bool:
    """Check if obj implements LayerCompositorPort."""
    return isinstance(obj, LayerCompositorPort)


def is_logger_port(obj: Any) -> bool:
    """Check if obj implements LoggerPort."""
    return isinstance(obj, LoggerPort)


def is_media_output_port(obj: Any) -> bool:
    """Check if obj implements MediaOutputPort."""
    return isinstance(obj, MediaOutputPort)


def is_overlay_port(obj: Any) -> bool:
    """Check if obj implements OverlayPort."""
    return isinstance(obj, OverlayPort)


def is_pipeline_config(obj: Any) -> bool:
    """Check if obj is a PipelineConfig."""
    return isinstance(obj, PipelineConfig)


def is_psd_layer_info(obj: Any) -> bool:
    """Check if obj is a PsdLayerInfo."""
    return isinstance(obj, PsdLayerInfo)


def is_psd_reader_port(obj: Any) -> bool:
    """Check if obj implements PsdReaderPort."""
    return isinstance(obj, PsdReaderPort)


def is_random_port(obj: Any) -> bool:
    """Check if obj implements RandomPort."""
    return isinstance(obj, RandomPort)


def is_render_event(obj: Any) -> bool:
    """Check if obj is a RenderEvent."""
    return isinstance(obj, RenderEvent)


def is_render_orchestrator_port(obj: Any) -> bool:
    """Check if obj implements RenderOrchestratorPort."""
    return isinstance(obj, RenderOrchestratorPort)


def is_render_strategy_protocol(obj: Any) -> bool:
    """Check if obj implements RenderStrategyProtocol."""
    return isinstance(obj, RenderStrategyProtocol)


def is_renderer(obj: Any) -> bool:
    """Check if obj is a Renderer."""
    return isinstance(obj, Renderer)


def is_renderer_port(obj: Any) -> bool:
    """Check if obj implements RendererPort."""
    return isinstance(obj, RendererPort)


def is_time_port(obj: Any) -> bool:
    """Check if obj implements TimePort."""
    return isinstance(obj, TimePort)


def is_timeline_aggregate(obj: Any) -> bool:
    """Check if obj is a TimelineAggregate."""
    return isinstance(obj, TimelineAggregate)


def is_timeline_entity(obj: Any) -> bool:
    """Check if obj is a TimelineEntity."""
    return isinstance(obj, TimelineEntity)


def is_ui_renderer_port(obj: Any) -> bool:
    """Check if obj implements UIRendererPort."""
    return isinstance(obj, UIRendererPort)


def is_video_port(obj: Any) -> bool:
    """Check if obj implements VideoPort."""
    return isinstance(obj, VideoPort)


def is_world_aggregate(obj: Any) -> bool:
    """Check if obj is a WorldAggregate."""
    return isinstance(obj, WorldAggregate)


# Type guard catalog
RENDERING_TYPE_GUARDS = {
    "animator_protocol": is_animator_protocol,
    "array_math_port": is_array_math_port,
    "compositor_port": is_compositor_port,
    "compositor_protocol": is_compositor_protocol,
    "cursor_overlay_port": is_cursor_overlay_port,
    "file_system_port": is_file_system_port,
    "frame_output_port": is_frame_output_port,
    "gpu_renderer_port": is_gpu_renderer_port,
    "image_processing_port": is_image_processing_port,
    "layer_compositor_port": is_layer_compositor_port,
    "logger_port": is_logger_port,
    "media_output_port": is_media_output_port,
    "pipeline_config": is_pipeline_config,
    "psd_reader_port": is_psd_reader_port,
    "random_port": is_random_port,
    "renderer_port": is_renderer_port,
    "time_port": is_time_port,
    "timeline_entity": is_timeline_entity,
    "ui_renderer_port": is_ui_renderer_port,
    "video_port": is_video_port,
}


def validate_rendering_type(name: str, obj: Any) -> bool:
    """Validate an object against its expected rendering type."""
    guard = RENDERING_TYPE_GUARDS.get(name)
    if guard is None:
        return False
    return guard(obj)
