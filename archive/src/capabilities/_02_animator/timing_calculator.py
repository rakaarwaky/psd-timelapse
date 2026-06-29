"""
Module: timing_calculator.py

Tujuan:
    Layer properties → Frame duration per layer

Masalah:
    Each layer has different visual complexity; equal timing produces unnatural rhythm

Solusi:
    Computes complexity score from coverage ratio, aspect deviation, and center offset, then maps to frame count via configurable min/max formula
"""

from __future__ import annotations

import math
from typing import List

from ..animator_protocol import (
    ActionCategory,
    LayerEntity,
    LayerTiming,
)


def compute_complexity_score(
    layer: LayerEntity,
    canvas_width: int,
    canvas_height: int,
) -> float:
    """
    Compute a 0.0–1.0 complexity score for a layer.

    Factors:
        - Coverage ratio (larger layers = more complex to draw)
        - Aspect ratio deviation (unusual shapes = more detail)
        - Position offset from center (off-center = more intentional)

    Args:
        layer: The layer to analyze.
        canvas_width: Canvas width.
        canvas_height: Canvas height.

    Returns:
        Float between 0.0 (trivial) and 1.0 (very complex).
    """
    bounds = getattr(layer, "bounds", None)
    if bounds is None:
        return 0.1  # Minimal complexity for layers without bounds

    w = max(getattr(bounds, "width", 1), 1)
    h = max(getattr(bounds, "height", 1), 1)
    x = getattr(bounds, "x", 0)
    y = getattr(bounds, "y", 0)

    canvas_area = max(canvas_width * canvas_height, 1)
    layer_area = w * h

    # Factor 1: Coverage (0–1, capped at 1)
    coverage = min(layer_area / canvas_area, 1.0)

    # Factor 2: Aspect ratio deviation from 1:1 (elongated = more complex)
    aspect = max(w, h) / min(w, h)
    aspect_factor = min((aspect - 1.0) / 4.0, 1.0)  # Normalize: 5:1 → 1.0

    # Factor 3: Distance from canvas center (normalized)
    cx = x + w / 2
    cy = y + h / 2
    dx = abs(cx - canvas_width / 2) / max(canvas_width / 2, 1)
    dy = abs(cy - canvas_height / 2) / max(canvas_height / 2, 1)
    center_offset = math.sqrt(dx * dx + dy * dy) / math.sqrt(2)

    # Weighted combination
    score = (coverage * 0.5) + (aspect_factor * 0.2) + (center_offset * 0.3)
    return max(0.05, min(score, 1.0))


def determine_action_category(
    layer: LayerEntity,
    complexity: float,
) -> ActionCategory:
    """
    Determine the action category for a layer.

    This maps to how the layer was likely created:
        - PAINT for complex detail work
        - DRAG for large structural moves
        - TRANSFORM for adjustments
    """
    name = getattr(layer, "name", "").lower()

    if "group" in name or "folder" in name:
        return ActionCategory.STRUCTURAL

    if complexity > 0.6:
        return ActionCategory.PAINT
    elif complexity > 0.3:
        return ActionCategory.DRAG
    else:
        return ActionCategory.TRANSFORM


def calculate_layer_timings(
    layers: List[LayerEntity],
    canvas_width: int,
    canvas_height: int,
    fps: int = 24,
    min_reveal_seconds: float = 0.5,
    max_reveal_seconds: float = 8.0,
    hold_seconds: float = 0.2,
) -> List[LayerTiming]:
    """
    Calculate timing for every layer in the PSD.

    The core formula:
        reveal_seconds = min_reveal + complexity * (max_reveal - min_reveal)
        reveal_frames = reveal_seconds * fps

    Args:
        layers: All PSD layers.
        canvas_width: Canvas width.
        canvas_height: Canvas height.
        fps: Target frame rate.
        min_reveal_seconds: Minimum reveal duration.
        max_reveal_seconds: Maximum reveal duration.
        hold_seconds: Pause after each layer reveal.

    Returns:
        List of LayerTiming objects.
    """
    hold_frames = max(1, int(hold_seconds * fps))
    timings: List[LayerTiming] = []

    for i, layer in enumerate(layers):
        layer_id = str(layer.id) if hasattr(layer, "id") else str(i)
        layer_name = getattr(layer, "name", f"Layer_{i}")

        complexity = compute_complexity_score(layer, canvas_width, canvas_height)
        category = determine_action_category(layer, complexity)

        # Core timing formula
        reveal_seconds = min_reveal_seconds + complexity * (
            max_reveal_seconds - min_reveal_seconds
        )
        reveal_frames = max(1, int(reveal_seconds * fps))

        timings.append(
            LayerTiming(
                layer_id=layer_id,
                layer_name=layer_name,
                reveal_frames=reveal_frames,
                hold_frames=hold_frames,
                total_frames=reveal_frames + hold_frames,
                complexity_score=round(complexity, 3),
                action_category=category,
            )
        )

    return timings


def compute_total_duration(
    timings: List[LayerTiming],
    fps: int = 24,
) -> float:
    """
    Compute total video duration in seconds from layer timings.
    """
    total_frames = sum(t.total_frames for t in timings)
    return total_frames / max(fps, 1)
