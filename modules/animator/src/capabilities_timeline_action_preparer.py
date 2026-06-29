"""
Module: prepare_timeline_actions.py

Tujuan:
    Timeline → Resolved actions with timing, paths, and frame mappings

Masalah:
    Raw timeline actions lack concrete frame numbers and interpolated positions

Solusi:
    Resolves actions into frame-level states: computes start/end frames, generates motion paths, assigns render states
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..animator_protocol import (
    ActionCategory,
    # Visual
    BlendMode,
    BrushCursorData,
    BrushPathType,
    # Entities
    LayerEntity,
    PathDirection,
    Policy_CursorMovement,
    PolicyDiscreteActionSequencing,
    Pressure,
    ToolType,
    VisibilityState,
)


def prepare_timeline_actions(
    layers: List[LayerEntity],
    canvas_width: int,
    canvas_height: int,
    action_sequencing: PolicyDiscreteActionSequencing = None,
) -> List[Dict[str, Any]]:
    """
    Analyze layers and prepare animation action descriptors.

    For each layer, determines:
    - Action category (MOTION, REVEAL, EFFECT)
    - Tool type (BRUSH, DRAG, ZOOM)
    - Brush configuration (cursor data, pressure, path type)
    - Visibility transitions
    - Blend mode application order

    Args:
        layers: List of layers to prepare actions for.
        canvas_width: Canvas width for position calculations.
        canvas_height: Canvas height for position calculations.
        action_sequencing: Optional policy for action ordering.

    Returns:
        List of action descriptor dicts, one per animatable layer.
    """
    actions = []
    cursor_policy = Policy_CursorMovement()

    for idx, layer in enumerate(layers):
        # Skip invisible layers
        if not layer.visible:
            continue

        # Determine action category from layer properties
        category = _classify_action_category(layer, canvas_width, canvas_height)

        # Determine tool type
        tool = _determine_tool_type(layer, category)

        # Build brush cursor data for brush-based animations
        cursor_data = None
        if tool == ToolType.BRUSH:
            cursor_data = _build_brush_cursor_data(layer, canvas_width, canvas_height)

        # Determine blend mode influence
        blend = _get_blend_mode(layer)

        # Build visibility transition
        visibility = VisibilityState.HIDDEN if idx > 0 else VisibilityState.VISIBLE

        # Determine path direction based on layer position
        path_dir = _determine_path_direction(layer, canvas_width, canvas_height)

        action_desc = {
            "layer_id": str(layer.id) if hasattr(layer, "id") else str(idx),
            "category": category,
            "tool": tool,
            "brush_cursor": cursor_data,
            "blend_mode": blend,
            "initial_visibility": visibility,
            "path_direction": path_dir,
            "concerns": _list_applicable_concerns(layer, category),
        }

        actions.append(action_desc)

    return actions


def _classify_action_category(
    layer: LayerEntity,
    canvas_width: int,
    canvas_height: int,
) -> ActionCategory:
    """
    Classify what kind of animation action a layer needs.
    """
    # Check for action hint override
    hint = getattr(layer, "action_hint", None)
    if hint is not None:
        hint_value = getattr(hint, "value", "")
        if hint_value == "[B]":
            return ActionCategory.REVEAL
        elif hint_value == "[D]":
            return ActionCategory.MOTION

    # Background layers (bottom, large coverage) → EFFECT (just appear)
    layer_area = getattr(layer, "bounds", None)
    if layer_area:
        width = getattr(layer_area, "width", 0)
        height = getattr(layer_area, "height", 0)
        canvas_area = canvas_width * canvas_height
        if canvas_area > 0:
            coverage = (width * height) / canvas_area
            if coverage > 0.8 and getattr(layer, "z_index", None) is not None:
                z_val = getattr(layer.z_index, "value", 99)
                if z_val == 0:
                    return ActionCategory.EFFECT

    return ActionCategory.MOTION


def _determine_tool_type(
    layer: LayerEntity,
    category: ActionCategory,
) -> ToolType:
    """
    Determine which tool type to simulate for this layer's animation.
    """
    if category == ActionCategory.REVEAL:
        return ToolType.BRUSH
    elif category == ActionCategory.EFFECT:
        return ToolType.ERASER  # Just appearing, no real tool
    else:
        return ToolType.MOVE


def _build_brush_cursor_data(
    layer: LayerEntity,
    canvas_width: int,
    canvas_height: int,
) -> BrushCursorData:
    """
    Build brush cursor configuration for brush-reveal animations.
    """
    # Pressure varies with layer size (larger = heavier strokes)
    layer_bounds = getattr(layer, "bounds", None)
    layer_width = getattr(layer_bounds, "width", 100) if layer_bounds else 100
    layer_height = getattr(layer_bounds, "height", 100) if layer_bounds else 100

    # Normalize pressure: larger layers → higher pressure
    area_ratio = (layer_width * layer_height) / max(canvas_width * canvas_height, 1)
    pressure_value = min(0.3 + area_ratio * 0.7, 1.0)

    pressure = Pressure(value=pressure_value)

    # Brush path type: elongated layers get straight, others get curved
    if layer_width > 0 and layer_height > 0:
        aspect = layer_width / layer_height
        if aspect > 2.0 or aspect < 0.5:
            path_type = BrushPathType.STRAIGHT
        else:
            path_type = BrushPathType.CURVED
    else:
        path_type = BrushPathType.STRAIGHT

    return BrushCursorData(
        pressure=pressure,
        brush_path_type=path_type,
        path_direction=PathDirection.FORWARD,
    )


def _get_blend_mode(layer: LayerEntity) -> BlendMode:
    """
    Extract the blend mode from a layer, defaulting to NORMAL.
    """
    blend = getattr(layer, "blend_mode", None)
    if blend is not None and isinstance(blend, BlendMode):
        return blend
    return BlendMode.NORMAL


def _determine_path_direction(
    layer: LayerEntity,
    canvas_width: int,
    canvas_height: int,
) -> PathDirection:
    """
    Determine animation path direction based on layer position.
    """
    center = getattr(layer, "center", None)
    if center is None:
        return PathDirection.FORWARD

    cx = getattr(center, "x", canvas_width / 2)
    cy = getattr(center, "y", canvas_height / 2)

    # If layer is in the right half, animate from right (reverse)
    if cx > canvas_width / 2:
        return PathDirection.REVERSE
    return PathDirection.FORWARD


def _list_applicable_concerns(
    layer: LayerEntity,
    category: ActionCategory,
) -> List[str]:
    """
    List which animation concerns apply to this layer/action.
    """
    concerns = ["TransformConcern", "StateConcern"]

    if category == ActionCategory.MOTION:
        concerns.extend(["AnimationConcern", "TransitionConcern", "NavigationConcern"])
    elif category == ActionCategory.REVEAL:
        concerns.extend(["EasingConcern", "CacheConcern"])
    elif category == ActionCategory.EFFECT:
        concerns.extend(["PlaybackConcern", "SerializeConcern"])

    return concerns
