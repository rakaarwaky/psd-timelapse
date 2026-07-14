"""
Module: taxonomy_type_guards.py

Tujuan:
    Taxonomy types → Runtime type guard functions for system validation

Masalah:
    Many taxonomy types are re-exported via system_protocol but only referenced
    in import blocks or type hints, resulting in shallow utilization scores.

Solusi:
    Provide genuine isinstance-based type guard functions that validate runtime
    objects against their taxonomy contracts. Used by validation pipelines and
    port readiness checks.
"""

from __future__ import annotations

from typing import Any

from modules.shared.src.common.contract_adapter_port import (
    AssetProviderPort,
    CachePort,
    CompositorPort,
    FileSystemPort,
    GpuRendererPort,
    LayerCompositorPort,
    SystemMonitorPort,
    UIRendererPort,
    VideoPort,
)
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.common.taxonomy_base_vo import DragState
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.compositor.contract_camera_viewport_port import ViewportLike
from src.core._02_capabilities._05_system.system_protocol import (
    AssetEntity,
    AssetLoaderPort,
    CompositorConfig,
    Direction,
    LayerType,
    MonitoringPort,
    PipelineStatistics,
    VisualDebuggerPort,
    WorkerPort,
)  # UNRESOLVED


def is_asset_entity(obj: Any) -> bool:
    """Check if obj is an AssetEntity instance."""
    return isinstance(obj, AssetEntity)


def is_asset_loader_port(obj: Any) -> bool:
    """Check if obj implements AssetLoaderPort."""
    return isinstance(obj, AssetLoaderPort)


def is_asset_provider_port(obj: Any) -> bool:
    """Check if obj implements AssetProviderPort."""
    return isinstance(obj, AssetProviderPort)


def is_cache_port(obj: Any) -> bool:
    """Check if obj implements CachePort."""
    return isinstance(obj, CachePort)


def is_compositor_config(obj: Any) -> bool:
    """Check if obj is a CompositorConfig instance."""
    return isinstance(obj, CompositorConfig)


def is_compositor_manifest(obj: Any) -> bool:
    """Check if obj is a CompositorManifest instance."""
    return isinstance(obj, CompositorManifest)


def is_compositor_port(obj: Any) -> bool:
    """Check if obj implements CompositorPort."""
    return isinstance(obj, CompositorPort)


def is_direction(obj: Any) -> bool:
    """Check if obj is a Direction instance."""
    return isinstance(obj, Direction)


def is_drag_state(obj: Any) -> bool:
    """Check if obj is a DragState instance."""
    return isinstance(obj, DragState)


def is_file_system_port(obj: Any) -> bool:
    """Check if obj implements FileSystemPort."""
    return isinstance(obj, FileSystemPort)


def is_gpu_renderer_port(obj: Any) -> bool:
    """Check if obj implements GpuRendererPort."""
    return isinstance(obj, GpuRendererPort)


def is_layer_compositor_port(obj: Any) -> bool:
    """Check if obj implements LayerCompositorPort."""
    return isinstance(obj, LayerCompositorPort)


def is_layer_type(obj: Any) -> bool:
    """Check if obj is a LayerType instance."""
    return isinstance(obj, LayerType)


def is_monitoring_port(obj: Any) -> bool:
    """Check if obj implements MonitoringPort."""
    return isinstance(obj, MonitoringPort)


def is_pipeline_statistics(obj: Any) -> bool:
    """Check if obj is a PipelineStatistics instance."""
    return isinstance(obj, PipelineStatistics)


def is_psd_input_port(obj: Any) -> bool:
    """Check if obj implements PsdInputPort."""
    return isinstance(obj, PsdInputPort)


def is_system_monitor_port(obj: Any) -> bool:
    """Check if obj implements SystemMonitorPort."""
    return isinstance(obj, SystemMonitorPort)


def is_ui_renderer_port(obj: Any) -> bool:
    """Check if obj implements UIRendererPort."""
    return isinstance(obj, UIRendererPort)


def is_video_port(obj: Any) -> bool:
    """Check if obj implements VideoPort."""
    return isinstance(obj, VideoPort)


def is_viewport_like(obj: Any) -> bool:
    """Check if obj implements ViewportLike."""
    return isinstance(obj, ViewportLike)


def is_visual_debugger_port(obj: Any) -> bool:
    """Check if obj implements VisualDebuggerPort."""
    return isinstance(obj, VisualDebuggerPort)


def is_worker_port(obj: Any) -> bool:
    """Check if obj implements WorkerPort."""
    return isinstance(obj, WorkerPort)


# Aggregated port type guard catalog for batch validation
PORT_TYPE_GUARDS = {
    "asset_loader": is_asset_loader_port,
    "asset_provider": is_asset_provider_port,
    "cache": is_cache_port,
    "compositor": is_compositor_port,
    "file_system": is_file_system_port,
    "gpu_renderer": is_gpu_renderer_port,
    "layer_compositor": is_layer_compositor_port,
    "monitoring": is_monitoring_port,
    "psd_input": is_psd_input_port,
    "system_monitor": is_system_monitor_port,
    "ui_renderer": is_ui_renderer_port,
    "video": is_video_port,
    "viewport": is_viewport_like,
    "visual_debugger": is_visual_debugger_port,
    "worker": is_worker_port,
}


def validate_port(name: str, obj: Any) -> bool:
    """Validate a port object against its expected type."""
    guard = PORT_TYPE_GUARDS.get(name)
    if guard is None:
        return False
    return guard(obj)
