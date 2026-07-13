"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.

Manifest:
  - AdapterAnimatorManifestReader: Reads and parses compositor manifests.
  - AdapterAnimatorManifestWriter: Serializes and writes animator manifests.
"""

from .agent_animator_orchestrator import AnimatorAgent, MotionPipelineRunner, apply_easing_logic, configure_reveal_mask, create_base_vector, create_color_trace, initialize_mask_data, initialize_temporal_state, resolve_flow_conflict, validate_brush_config, validate_motion_path, validate_timeline_aggregate

from .capabilities_animation_path_builder import build_animation_curves, calculate_motion_blur_intensity, create_animation_path, ease_in_out, generate_bezier_curve, generate_motion, generate_quadratic_motion, interpolate_linear, interpolate_path, normalize_path_direction, resolve_speed, resolve_speed_preset, shortest_rotation_delta

from .capabilities_brush_animator import animate_brush, brush_entity_to_summary, get_brush_diameter, get_effective_opacity, get_effective_radius, is_brush_painting, is_brush_type, is_drag_type, update_brush_action

from .capabilities_brush_generator import apply_mask_to_layer, apply_pressure_curve, calculate_brush_size, create_brush_tool_for_layer, create_pressure_from_raw, generate_brush_path, generate_reveal_mask, generate_reveal_mask_v2, interpolate_brush_size, is_curve_path, needs_control_points, select_path_type

from .capabilities_camera_processor import build_camera_entity, camera_to_summary, compute_pan_speed, create_motion_blur_config, direct_camera_for_layers, get_camera_module_description, get_camera_zoom, get_zoom_level, is_camera_animating, is_camera_locked, resolve_zoom_intent

from .capabilities_drag_processor import generate_drag_path, is_dragging, is_idle, resolve_drag_state

from .capabilities_position_resolver import get_motion_vector, is_primary_axis, should_force_brush, should_force_drag

from .capabilities_timeline_processor import calculate_layer_timings, calculate_timeline, compute_complexity_score, compute_total_duration, create_animator, create_temporal_enforcer_state, determine_action_category, get_frame_dependencies, prepare_timeline_actions, record_event, count_active_layers

from .capabilities_validation_checker import ease_midpoint, ensure_uniform, get_default_brush_tool, guard_scale, is_painting_tool, is_retouching_tool, is_safe_scale, module_name, resolve_tool_type, validate_animator_outputs, validate_animator_type, validate_brush_size, validate_frame_count, validate_module

from .infrastructure_animator_manifest_reader import AdapterAnimatorManifestReader

from .infrastructure_animator_manifest_writer import AdapterAnimatorManifestWriter

__all__ = [
    "AnimatorAgent",
    "AdapterAnimatorManifestReader",
    "AdapterAnimatorManifestWriter",
    "MotionPipelineRunner",

    "animate_brush",
    "apply_easing_logic",
    "apply_mask_to_layer",
    "apply_pressure_curve",
    "build_animation_curves",
    "build_camera_entity",
    "brush_entity_to_summary",
    "calculate_brush_size",

    "calculate_layer_timings",
    "calculate_motion_blur_intensity",

    "calculate_timeline",

    "camera_to_summary",
    "compute_complexity_score",
    "compute_pan_speed",
    "compute_total_duration",
    "configure_reveal_mask",
    "count_active_layers",
    "create_animation_path",
    "create_animator",
    "create_base_vector",
    "create_brush_tool_for_layer",
    "create_color_trace",

    "create_motion_blur_config",
    "create_pressure_from_raw",
    "create_temporal_enforcer_state",
    "determine_action_category",
    "direct_camera_for_layers",
    "ease_in_out",
    "ease_midpoint",
    "ensure_uniform",

    "generate_bezier_curve",
    "generate_brush_path",
    "generate_drag_path",
    "generate_motion",
    "generate_quadratic_motion",
    "generate_reveal_mask",
    "generate_reveal_mask_v2",
    "get_brush_diameter",
    "get_camera_module_description",
    "get_camera_zoom",
    "get_default_brush_tool",
    "get_effective_opacity",
    "get_effective_radius",
    "get_frame_dependencies",
    "get_motion_vector",
    "get_zoom_level",
    "guard_scale",

    "initialize_mask_data",
    "initialize_temporal_state",
    "interpolate_brush_size",
    "interpolate_linear",
    "interpolate_path",
    "is_brush_painting",
    "is_brush_type",
    "is_camera_animating",
    "is_camera_locked",
    "is_curve_path",
    "is_drag_type",
    "is_dragging",
    "is_idle",
    "is_painting_tool",
    "is_primary_axis",
    "is_retouching_tool",
    "is_safe_scale",
    "module_name",
    "needs_control_points",
    "normalize_path_direction",
    "prepare_timeline_actions",
    "record_event",
    "resolve_drag_state",
    "resolve_flow_conflict",
    "resolve_speed",
    "resolve_speed_preset",
    "resolve_tool_type",
    "resolve_zoom_intent",
    "select_path_type",

    "should_force_brush",
    "should_force_drag",
    "shortest_rotation_delta",
    "validate_animator_outputs",
    "validate_animator_type",
    "validate_brush_config",
    "validate_brush_size",

    "validate_frame_count",
    "validate_module",
    "validate_motion_path",
    "validate_timeline_aggregate",
    "update_brush_action",
]
