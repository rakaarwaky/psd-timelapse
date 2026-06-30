"""
Layer Analysis Module

Combines: orientation_detector, path_direction, layer_sorter

Responsibilities:
- Layer bounds → Orientation classification
- Orientation + action type → Path direction
- Unordered layers → Z-index sorted layer list
"""

from __future__ import annotations

from typing import List

from .scripting_protocol import (
    LayerEntity,
    Orientation,
    PathDirection,
    RevealStyle as ActionType,
)
from modules.shared.src.common.taxonomy_layer_entity import VisualLayer


# --- Orientation Detector ---


def get_orientation(layer: LayerEntity) -> Orientation:
    """
    Determine layer orientation from bounding box.

    Args:
        layer: LayerEntity to analyze.

    Returns:
        Orientation enum value.
    """
    width = layer.bounds.width
    height = layer.bounds.height

    if width > height:
        return Orientation.HORIZONTAL
    elif height > width:
        return Orientation.VERTICAL
    else:
        return Orientation.SQUARE  # Treated as HORIZONTAL for animation


# --- Path Direction ---


def get_path_direction(
    orientation: Orientation, action_type: ActionType
) -> PathDirection:
    """
    Determine path direction based on layer orientation and animation type.

    Rules:
    - DRAG on Horizontal layer → Vertical path
    - DRAG on Vertical layer → Horizontal path
    - BRUSH on Horizontal layer → Horizontal path
    - BRUSH on Vertical layer → Vertical path

    Args:
        orientation: Layer orientation.
        action_type: Animation type.

    Returns:
        PathDirection for the animation.
    """
    is_horizontal = orientation in (Orientation.HORIZONTAL, Orientation.SQUARE)

    if action_type == ActionType.DRAG:
        # Drag moves opposite to orientation
        return PathDirection.VERTICAL if is_horizontal else PathDirection.HORIZONTAL
    else:
        # Brush reveals along orientation
        return PathDirection.HORIZONTAL if is_horizontal else PathDirection.VERTICAL


# --- Layer Sorter ---


def sort_layers_by_z_index(layers: list[LayerEntity]) -> list[LayerEntity]:
    """Sort layers by z_index ascending (bottom layer first)."""
    return sorted(layers, key=lambda layer: layer.z_index.value)


# --- PSD Layer Validation ---


def validate_psd_layers(layers: List[VisualLayer]) -> List[VisualLayer]:
    """
    Basic validation for PSD layer list.

    Returns:
        Filtered list of non-None layers.
    """
    return [layer for layer in layers if layer is not None]


# --- Complexity ---


def calculate_complexity(layer: VisualLayer) -> float:
    """
    Calculate normalized complexity from layer bounds.

    Returns:
        Float between 0.0 and 1.0.
    """
    canvas_area = 1920 * 1080
    layer_area = layer.bounds.width * layer.bounds.height
    return min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0
