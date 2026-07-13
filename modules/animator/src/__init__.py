"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.

Manifest:
  - AdapterAnimatorManifestReader: Reads and parses compositor manifests.
  - AdapterAnimatorManifestWriter: Serializes and writes animator manifests.
"""

from .agent_animator_orchestrator import AnimatorAgent, MotionPipelineRunner, align_to_container, apply_easing_logic, calculate_centroid, calculate_segment_duration, configure_reveal_mask, create_base_vector, create_color_trace, create_cursor_entity, initialize_mask_data, initialize_temporal_state, resolve_flow_conflict, set_cursor_style, validate_brush_config, validate_cursor_interaction, validate_motion_path, validate_timeline_aggregate

from .capabilities_animation_path_builder import build_animation_curves, calculate_motion_blur_intensity, calculate_travel_distance, create_animation_path, ease_in_out, generate_bezier_curve, generate_motion, generate_quadratic_motion, interpolate_linear, interpolate_path, normalize_path_direction, resolve_speed, resolve_speed_preset, shortest_rotation_delta

from .capabilities_brush_generator import apply_mask_to_layer, apply_pressure_curve, brush_entity_to_summary, calculate_brush_size, create_brush_tool_for_layer, create_pressure_from_raw, generate_brush_path, generate_reveal_mask, generate_reveal_mask_v2, get_brush_diameter, get_effective_opacity, get_effective_radius, interpolate_brush_size, is_brush_painting, is_brush_type, is_curve_path, is_drag_type, needs_control_points, select_path_type, update_brush_action

from .capabilities_camera_processor import build_camera_entity, build_timeline_for_sequence, camera_to_summary, compute_pan_speed, create_motion_blur_config, direct_camera_for_layers, get_camera_module_description, get_camera_zoom, get_zoom_level, is_camera_animating, is_camera_locked, plan_virtual_actor_emotion, resolve_zoom_intent

from .capabilities_drag_processor import generate_drag_path, is_dragging, is_idle, resolve_drag_state

from .capabilities_position_resolver import extract_action_hint, flip_anchor_horizontal, flip_anchor_vertical, get_motion_vector, has_hint, is_primary_axis, should_force_brush, should_force_drag

from .capabilities_timeline_processor import calculate_layer_timings, calculate_timeline, compute_complexity_score, compute_total_duration, create_temporal_enforcer_state, determine_action_category, get_frame_dependencies, prepare_timeline_actions, record_event, count_active_layers

from .capabilities_validation_checker import ease_midpoint, ensure_uniform, get_default_brush_tool, guard_scale, is_painting_tool, is_retouching_tool, is_safe_scale, module_name, resolve_tool_type, validate_animator_outputs, validate_animator_type, validate_brush_size, validate_frame_count, validate_module

from .capabilities_animation_handler import animate_brush, animate_drag, generate_drag_path as generate_drag_path_proto

from .infrastructure_animator_base_reader import AnimatorBaseReader
from .infrastructure_cubic_bezier import cubic_bezier
from .infrastructure_animator_manifest_reader import AdapterAnimatorManifestReader
from .infrastructure_animator_manifest_writer import AdapterAnimatorManifestWriter

__all__ = [
    "AnimatorAgent",
    "AnimatorBaseReader",
    "AdapterAnimatorManifestReader",
    "AdapterAnimatorManifestWriter",
    "MotionPipelineRunner",
    "align_to_container",
    "animate_brush",
    "animate_drag",
    "apply_easing_logic",
    "apply_mask_to_layer",
    "apply_pressure_curve",
    "build_animation_curves",
    "build_camera_entity",
    "build_timeline_for_sequence",
    "brush_entity_to_summary",
    "calculate_brush_size",
    "calculate_centroid",
    "calculate_layer_timings",
    "calculate_motion_blur_intensity",
    "calculate_segment_duration",
    "calculate_timeline",
    "calculate_travel_distance",
    "camera_to_summary",
    "compute_complexity_score",
    "compute_pan_speed",
    "compute_total_duration",
    "configure_reveal_mask",
    "count_active_layers",
    "create_animation_path",
    "create_base_vector",
    "create_brush_tool_for_layer",
    "create_color_trace",
    "create_cursor_entity",
    "create_motion_blur_config",
    "create_pressure_from_raw",
    "create_temporal_enforcer_state",
    "cubic_bezier",
    "determine_action_category",
    "direct_camera_for_layers",
    "ease_in_out",
    "ease_midpoint",
    "ensure_uniform",
    "extract_action_hint",
    "flip_anchor_horizontal",
    "flip_anchor_vertical",
    "generate_bezier_curve",
    "generate_brush_path",
    "generate_drag_path",
    "generate_drag_path_proto",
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
    "has_hint",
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
    "plan_virtual_actor_emotion",
    "prepare_timeline_actions",
    "record_event",
    "resolve_drag_state",
    "resolve_flow_conflict",
    "resolve_speed",
    "resolve_speed_preset",
    "resolve_tool_type",
    "resolve_zoom_intent",
    "select_path_type",
    "set_cursor_style",
    "should_force_brush",
    "should_force_drag",
    "shortest_rotation_delta",
    "validate_animator_outputs",
    "validate_animator_type",
    "validate_brush_config",
    "validate_brush_size",
    "validate_cursor_interaction",
    "validate_frame_count",
    "validate_module",
    "validate_motion_path",
    "validate_timeline_aggregate",
    "update_brush_action",
]
