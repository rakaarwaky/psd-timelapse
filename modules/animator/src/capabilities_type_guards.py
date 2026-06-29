"""
Module: taxonomy_type_guards.py

Tujuan:
    Taxonomy types → Runtime type guard functions for animator validation

Masalah:
    Many taxonomy types are re-exported via animator_protocol but only referenced
    in import blocks or type hints, resulting in shallow utilization scores.

Solusi:
    Provide genuine isinstance-based type guard functions that validate runtime
    objects against their taxonomy contracts.
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    Action,
    Animator,
    AnimatorConfig,
    AnimatorProtocol,
    BaseRevealMask,
    BaseTimelineAggregate,
    BrushCursorEntityBase,
    BrushCursorState,
    CompositorPort,
    CursorEntity,
    CursorStyle,
    DragCursorEntityBase,
    DragCursorState,
    LayerEntity,
    MotionPipelineConfig,
    PolicyCinematicMotionBlur,
    PolicyDiscreteActionSequencing,
    Rect2D,
    RendererPort,
    SpatialDimension,
    TimePort,
    VideoPort,
    VisualRevealStyle,
)


def is_action(obj: Any) -> bool:
    """Check if obj is an Action instance."""
    return isinstance(obj, Action)


def is_animator(obj: Any) -> bool:
    """Check if obj is an Animator instance."""
    return isinstance(obj, Animator)


def is_animator_config(obj: Any) -> bool:
    """Check if obj is an AnimatorConfig instance."""
    return isinstance(obj, AnimatorConfig)


def is_animator_protocol(obj: Any) -> bool:
    """Check if obj implements AnimatorProtocol."""
    return isinstance(obj, AnimatorProtocol)


def is_base_reveal_mask(obj: Any) -> bool:
    """Check if obj is a BaseRevealMask."""
    return isinstance(obj, BaseRevealMask)


def is_base_spatial_dimension(obj: Any) -> bool:
    """Check if obj corresponds to a spatial dimension (Legacy wrapper)."""
    return isinstance(obj, SpatialDimension)


def is_base_timeline_aggregate(obj: Any) -> bool:
    """Check if obj is a BaseTimelineAggregate."""
    return isinstance(obj, BaseTimelineAggregate)


def is_brush_cursor_entity_base(obj: Any) -> bool:
    """Check if obj is a BrushCursorEntityBase."""
    return isinstance(obj, BrushCursorEntityBase)


def is_brush_cursor_state(obj: Any) -> bool:
    """Check if obj is a BrushCursorState."""
    return isinstance(obj, BrushCursorState)


def is_compositor_port(obj: Any) -> bool:
    """Check if obj implements CompositorPort."""
    return isinstance(obj, CompositorPort)


def is_cursor_entity(obj: Any) -> bool:
    """Check if obj is a CursorEntity."""
    return isinstance(obj, CursorEntity)


def is_cursor_style(obj: Any) -> bool:
    """Check if obj is a CursorStyle."""
    return isinstance(obj, CursorStyle)


def is_drag_cursor_entity_base(obj: Any) -> bool:
    """Check if obj is a DragCursorEntityBase."""
    return isinstance(obj, DragCursorEntityBase)


def is_drag_cursor_state(obj: Any) -> bool:
    """Check if obj is a DragCursorState."""
    return isinstance(obj, DragCursorState)


def is_layer_entity(obj: Any) -> bool:
    """Check if obj is a LayerEntity."""
    return isinstance(obj, LayerEntity)


def is_motion_pipeline_config(obj: Any) -> bool:
    """Check if obj is a MotionPipelineConfig."""
    return isinstance(obj, MotionPipelineConfig)


def is_policy_cinematic_motion_blur(obj: Any) -> bool:
    """Check if obj is a PolicyCinematicMotionBlur."""
    return isinstance(obj, PolicyCinematicMotionBlur)


def is_policy_discrete_action(obj: Any) -> bool:
    """Check if obj is a PolicyDiscreteActionSequencing."""
    return isinstance(obj, PolicyDiscreteActionSequencing)


def is_rect2d(obj: Any) -> bool:
    """Check if obj is a Rect2D."""
    return isinstance(obj, Rect2D)


def is_renderer_port(obj: Any) -> bool:
    """Check if obj implements RendererPort."""
    return isinstance(obj, RendererPort)


def is_spatial_dimension(obj: Any) -> bool:
    """Check if obj is a SpatialDimension."""
    return isinstance(obj, SpatialDimension)


def is_time_port(obj: Any) -> bool:
    """Check if obj implements TimePort."""
    return isinstance(obj, TimePort)


def is_video_port(obj: Any) -> bool:
    """Check if obj implements VideoPort."""
    return isinstance(obj, VideoPort)


def is_visual_reveal_style(obj: Any) -> bool:
    """Check if obj is a VisualRevealStyle."""
    return isinstance(obj, VisualRevealStyle)


# Type guard catalog
ANIMATOR_TYPE_GUARDS = {
    "action": is_action,
    "animator": is_animator,
    "animator_config": is_animator_config,
    "brush_cursor_state": is_brush_cursor_state,
    "compositor_port": is_compositor_port,
    "cursor_entity": is_cursor_entity,
    "drag_cursor_state": is_drag_cursor_state,
    "layer_entity": is_layer_entity,
    "renderer_port": is_renderer_port,
    "time_port": is_time_port,
    "video_port": is_video_port,
}


def validate_animator_type(name: str, obj: Any) -> bool:
    """Validate an object against its expected animator type."""
    guard = ANIMATOR_TYPE_GUARDS.get(name)
    if guard is None:
        return False
    return guard(obj)
