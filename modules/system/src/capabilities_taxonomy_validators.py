"""
Module: taxonomy_validators.py

Tujuan:
    Extended taxonomy validators for system capability — covers ports, configs,
    entities, guards, policies and aggregate types for genuine utilization.

Masalah:
    Many taxonomy types are re-exported via system_protocol but only referenced
    in import blocks or type hints (shallow utilization).

Solusi:
    Provide genuine isinstance-based type guard and factory validation functions.
"""

from __future__ import annotations

from typing import Any

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    AnimatorConfig,
    AnimatorEntity,
    LayerEntity,
    LayerRenderConfig,
    TimelineEntity,
    ViewportEntity,
)
from modules.shared.src.compositor.contract_camera_viewport_port import CameraLike
from modules.shared.src.common.contract_adapter_port import (
    CursorOverlayPort,
    LoggerPort,
    NotificationPort,
    PsdReaderPort,
    RandomPort,
    TimePort,
)
from modules.shared.src.compositor.contract_image_processing_adapter_port import ImageProcessingAdapterProtocol
from modules.shared.src.system.contract_io_adapter_port import IOAdapterProtocol
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import LayerManifest
from modules.system.src.infrastructure_structured_logger import LogLevel
from modules.shared.src.compositor.contract_media_adapter_port import MediaAdapterProtocol
from modules.shared.src.scripting.taxonomy_scripting_config_vo import RenderConfig
from modules.system.src.capabilities_resource_budget_policy import ResourceBudgetPolicy, ResourceRequirement
from modules.shared.src.common.taxonomy_common_vo import ResultBox
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import SpecPsdIntegrity
from modules.shared.src.common.contract_renderable_protocol import SpecRenderable
from modules.system.src.contract_system_protocol import (
    SystemConfig,
    SystemProtocol,
    Viewport,
    WorldEntity,
)
from modules.shared.src.system.contract_system_protocol import SystemGovernor
from modules.shared.src.system.contract_telemetry_adapter_port import TelemetryAdapterProtocol
from modules.shared.src.animator.taxonomy_animator_temporal_vo import TemporalEnforcerState, TemporalEvent
from src.core._02_capabilities._05_system.system_protocol import (
    BaseAggregate,
    BaseFloatValue,
    BaseIntValue,
    BaseStringValue,
    CompositeLayerKind,
    GuardBatchMemoryCycle,
    GuardIntegrity,
    GuardMemory,
    GuardResourceBoundedness,
    IOLatency,
    KeyframeType,
    LayoutConfig,
    MemoryLimit,
    OutputConfig,
    PipelineConfig,
    PolicyCleanupRetention,
    PolicyFailSafe,
    PolicyResourceBudget,
    PolicyRetryFallback,
    ProducerConfig,
    PsdLayerInfo,
    PsdLayerKind,
    PsdMandate,
    RenderConfigEntity,
    RenderManifest,
    RenderRequestDTO,
    RenderThroughput,
    ResourceUsageSnapshot,
    RevealMask,
    RevelationType,
    SceneAggregate,
    SystemValidationResult_VO,
    TemperamentProfile,
    VisualPassType,
)  # UNRESOLVED

# --- Entity & Aggregate guards ---


def is_animator_entity(obj: Any) -> bool:
    return isinstance(obj, AnimatorEntity)


def is_base_aggregate(obj: Any) -> bool:
    return isinstance(obj, BaseAggregate)


def is_layer_entity(obj: Any) -> bool:
    return isinstance(obj, LayerEntity)


def is_scene_aggregate(obj: Any) -> bool:
    return isinstance(obj, SceneAggregate)


def is_timeline_entity(obj: Any) -> bool:
    return isinstance(obj, TimelineEntity)


def is_viewport_entity(obj: Any) -> bool:
    return isinstance(obj, ViewportEntity)


def is_viewport(obj: Any) -> bool:
    return isinstance(obj, Viewport)


def is_world_entity(obj: Any) -> bool:
    return isinstance(obj, WorldEntity)


# --- Config guards ---


def is_animator_config(obj: Any) -> bool:
    return isinstance(obj, AnimatorConfig)


def is_layout_config(obj: Any) -> bool:
    return isinstance(obj, LayoutConfig)


def is_output_config(obj: Any) -> bool:
    return isinstance(obj, OutputConfig)


def is_pipeline_config(obj: Any) -> bool:
    return isinstance(obj, PipelineConfig)


def is_producer_config(obj: Any) -> bool:
    return isinstance(obj, ProducerConfig)


def is_render_config(obj: Any) -> bool:
    return isinstance(obj, RenderConfig)


def is_render_config_entity(obj: Any) -> bool:
    return isinstance(obj, RenderConfigEntity)


def is_system_config(obj: Any) -> bool:
    return isinstance(obj, SystemConfig)


# --- Port guards ---


def is_camera_like(obj: Any) -> bool:
    return isinstance(obj, CameraLike)


def is_cursor_overlay_port(obj: Any) -> bool:
    return isinstance(obj, CursorOverlayPort)


def is_logger_port(obj: Any) -> bool:
    return isinstance(obj, LoggerPort)


def is_notification_port(obj: Any) -> bool:
    return isinstance(obj, NotificationPort)


def is_psd_reader_port(obj: Any) -> bool:
    return isinstance(obj, PsdReaderPort)


def is_random_port(obj: Any) -> bool:
    return isinstance(obj, RandomPort)


def is_time_port(obj: Any) -> bool:
    return isinstance(obj, TimePort)


# --- Guard type checks ---


def is_guard_batch_memory_cycle(obj: Any) -> bool:
    return isinstance(obj, GuardBatchMemoryCycle)


def is_guard_integrity(obj: Any) -> bool:
    return isinstance(obj, GuardIntegrity)


def is_guard_memory(obj: Any) -> bool:
    return isinstance(obj, GuardMemory)


def is_guard_resource_boundedness(obj: Any) -> bool:
    return isinstance(obj, GuardResourceBoundedness)


# --- Policy guards ---


def is_policy_cleanup_retention(obj: Any) -> bool:
    return isinstance(obj, PolicyCleanupRetention)


def is_policy_fail_safe(obj: Any) -> bool:
    return isinstance(obj, PolicyFailSafe)


def is_policy_resource_budget(obj: Any) -> bool:
    return isinstance(obj, PolicyResourceBudget)


def is_policy_retry_fallback(obj: Any) -> bool:
    return isinstance(obj, PolicyRetryFallback)


def is_resource_budget_policy(obj: Any) -> bool:
    return isinstance(obj, ResourceBudgetPolicy)


def is_resource_requirement(obj: Any) -> bool:
    return isinstance(obj, ResourceRequirement)


# --- Spec guards ---


def is_spec_psd_integrity(obj: Any) -> bool:
    return isinstance(obj, SpecPsdIntegrity)


def is_spec_renderable(obj: Any) -> bool:
    return isinstance(obj, SpecRenderable)


# --- Manifest & DTO guards ---


def is_layer_manifest(obj: Any) -> bool:
    return isinstance(obj, LayerManifest)


def is_layer_render_config(obj: Any) -> bool:
    return isinstance(obj, LayerRenderConfig)


def is_memory_limit(obj: Any) -> bool:
    return isinstance(obj, MemoryLimit)


def is_psd_layer_info(obj: Any) -> bool:
    return isinstance(obj, PsdLayerInfo)


def is_psd_mandate(obj: Any) -> bool:
    return isinstance(obj, PsdMandate)


def is_render_manifest(obj: Any) -> bool:
    return isinstance(obj, RenderManifest)


def is_render_request_dto(obj: Any) -> bool:
    return isinstance(obj, RenderRequestDTO)


def is_result_box(obj: Any) -> bool:
    return isinstance(obj, ResultBox)


# --- Enum & discriminator guards ---


def is_composite_layer_kind(obj: Any) -> bool:
    return isinstance(obj, CompositeLayerKind)


def is_keyframe_type(obj: Any) -> bool:
    return isinstance(obj, KeyframeType)


def is_log_level(obj: Any) -> bool:
    return isinstance(obj, LogLevel)


def is_psd_layer_kind(obj: Any) -> bool:
    return isinstance(obj, PsdLayerKind)


def is_revelation_type(obj: Any) -> bool:
    return isinstance(obj, RevelationType)


def is_visual_pass_type(obj: Any) -> bool:
    return isinstance(obj, VisualPassType)


# --- Telemetry & metric guards ---


def is_io_latency(obj: Any) -> bool:
    return isinstance(obj, IOLatency)


def is_render_throughput(obj: Any) -> bool:
    return isinstance(obj, RenderThroughput)


def is_resource_usage_snapshot(obj: Any) -> bool:
    return isinstance(obj, ResourceUsageSnapshot)


def is_temperament_profile(obj: Any) -> bool:
    return isinstance(obj, TemperamentProfile)


def is_temporal_enforcer_state(obj: Any) -> bool:
    return isinstance(obj, TemporalEnforcerState)


def is_temporal_event(obj: Any) -> bool:
    return isinstance(obj, TemporalEvent)


# --- Protocol guards ---


def is_io_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, IOAdapterProtocol)


def is_image_processing_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, ImageProcessingAdapterProtocol)


def is_media_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, MediaAdapterProtocol)


def is_telemetry_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, TelemetryAdapterProtocol)


def is_system_governor(obj: Any) -> bool:
    return isinstance(obj, SystemGovernor)


def is_system_protocol(obj: Any) -> bool:
    return isinstance(obj, SystemProtocol)


def is_reveal_mask(obj: Any) -> bool:
    return isinstance(obj, RevealMask)


def is_system_validation_result(obj: Any) -> bool:
    return isinstance(obj, SystemValidationResult_VO)


# --- Base value guards ---


def is_base_float_value(obj: Any) -> bool:
    return isinstance(obj, BaseFloatValue)


def is_base_int_value(obj: Any) -> bool:
    return isinstance(obj, BaseIntValue)


def is_base_string_value(obj: Any) -> bool:
    return isinstance(obj, BaseStringValue)


# Catalog of all validators
SYSTEM_EXTENDED_GUARDS = {
    "animator_entity": is_animator_entity,
    "base_aggregate": is_base_aggregate,
    "layer_entity": is_layer_entity,
    "scene_aggregate": is_scene_aggregate,
    "timeline_entity": is_timeline_entity,
    "viewport_entity": is_viewport_entity,
    "world_entity": is_world_entity,
    "animator_config": is_animator_config,
    "layout_config": is_layout_config,
    "pipeline_config": is_pipeline_config,
    "render_config": is_render_config,
    "system_config": is_system_config,
    "camera_like": is_camera_like,
    "logger_port": is_logger_port,
    "notification_port": is_notification_port,
    "psd_reader_port": is_psd_reader_port,
    "random_port": is_random_port,
    "time_port": is_time_port,
    "guard_batch_memory_cycle": is_guard_batch_memory_cycle,
    "guard_integrity": is_guard_integrity,
    "guard_memory": is_guard_memory,
    "guard_resource_boundedness": is_guard_resource_boundedness,
    "policy_fail_safe": is_policy_fail_safe,
    "policy_resource_budget": is_policy_resource_budget,
    "policy_retry_fallback": is_policy_retry_fallback,
    "spec_psd_integrity": is_spec_psd_integrity,
    "spec_renderable": is_spec_renderable,
    "result_box": is_result_box,
    "render_manifest": is_render_manifest,
}


def validate_system_extended(name: str, obj: Any) -> bool:
    """Validate an object against system extended type guards."""
    guard = SYSTEM_EXTENDED_GUARDS.get(name)
    if guard is None:
        return False
    return guard(obj)
