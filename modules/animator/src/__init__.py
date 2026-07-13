"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.

Manifest:
  - AdapterAnimatorManifestReader: Reads and parses compositor manifests.
  - AdapterAnimatorManifestWriter: Serializes and writes animator manifests.
"""

from .agent_animator_orchestrator import AnimatorAgent

from .capabilities_animation_path_builder import (
    build_animation_curves,
    calculate_motion_blur_intensity,
    generate_bezier_curve,
    interpolate_linear,
    generate_motion,
    ease_in_out,
    interpolate_path,
    normalize_path_direction,
    get_direction_vector,
    reverse_direction,
    generate_quadratic_motion,
    normalize_rotation,
    shortest_rotation_delta,
    angle_from_radians,
    resolve_speed,
    resolve_speed_preset,
    calculate_travel_distance,
    create_animation_path,
)
from .capabilities_camera_processor import (
    direct_camera_for_layers,
    build_camera_entity,
    create_motion_blur_config,
    compute_pan_speed,
    plan_virtual_actor_emotion,
    build_timeline_for_sequence,
    get_camera_module_description,
    camera_to_summary,
    get_camera_zoom,
    is_camera_locked,
    is_camera_animating,
    resolve_zoom_intent,
    get_zoom_level,
)
from .capabilities_drag_processor import (
    animate_drag,
    generate_drag_path,
    resolve_drag_state,
    is_dragging,
    is_idle,
    generate_cursor_path,
    generate_layer_cursor_paths,
)
from .capabilities_position_resolver import (
    calculate_start_end_positions,
    resolve_direction,
    is_primary_axis,
    get_motion_vector,
    resolve_anchor_to_pixels,
    flip_anchor_horizontal,
    flip_anchor_vertical,
    extract_action_hint,
    should_force_drag,
    should_force_brush,
    has_hint,
    apply_micro_jitter,
    describe_jitter,
)

from .capabilities_timeline_processor import (
    calculate_timeline,
    create_animator,
)
from .capabilities_validation_checker import (
    validate_animator_outputs,
    validate_animator_type,
    validate_module,
)

from .infrastructure_animator_manifest_reader import AdapterAnimatorManifestReader
from .infrastructure_animator_manifest_writer import AdapterAnimatorManifestWriter

__all__ = [
    "AnimatorAgent",
    "AdapterAnimatorManifestReader",
    "AdapterAnimatorManifestWriter",
    "build_animation_curves",
    "calculate_motion_blur_intensity",
    "generate_bezier_curve",
    "interpolate_linear",
    "generate_motion",
    "ease_in_out",
    "interpolate_path",
    "normalize_path_direction",
    "get_direction_vector",
    "reverse_direction",
    "generate_quadratic_motion",
    "normalize_rotation",
    "shortest_rotation_delta",
    "angle_from_radians",
    "resolve_speed",
    "resolve_speed_preset",
    "calculate_travel_distance",
    "create_animation_path",
    "direct_camera_for_layers",
    "build_camera_entity",
    "create_motion_blur_config",
    "compute_pan_speed",
    "plan_virtual_actor_emotion",
    "build_timeline_for_sequence",
    "get_camera_module_description",
    "camera_to_summary",
    "get_camera_zoom",
    "is_camera_locked",
    "is_camera_animating",
    "resolve_zoom_intent",
    "get_zoom_level",
    "animate_drag",
    "generate_drag_path",
    "resolve_drag_state",
    "is_dragging",
    "is_idle",
    "generate_cursor_path",
    "generate_layer_cursor_paths",
    "calculate_start_end_positions",
    "resolve_direction",
    "is_primary_axis",
    "get_motion_vector",
    "resolve_anchor_to_pixels",
    "flip_anchor_horizontal",
    "flip_anchor_vertical",
    "extract_action_hint",
    "should_force_drag",
    "should_force_brush",
    "has_hint",
    "apply_micro_jitter",
    "describe_jitter",
    "calculate_timeline",
    "create_animator",
    "validate_animator_outputs",
    "validate_animator_type",
    "validate_module",
]
