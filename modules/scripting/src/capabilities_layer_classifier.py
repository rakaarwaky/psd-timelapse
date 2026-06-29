"""
Module: layer_classifier.py

Tujuan:
    Layer properties → LayerKind classification (background/structure/fill/detail/text/effect)

Masalah:
    Layer type must be inferred from name patterns, blend modes, and position heuristics

Solusi:
    Rule-based classifier using layer name, blend mode, opacity threshold, and position to assign LayerKind
"""

from __future__ import annotations


def classify_layer(layer: "LayerEntity") -> "ClassificationResult":
    """
    Intelligent layer classification based on image heuristics.

    Rules:
    1. BACKGROUND: z_index == 0 AND covers >80% canvas → No animation
    2. TEXTURE: aspect ratio elongated (>3:1 or <1:3) → Brush reveal
    3. LOGO/ELEMENT: centered, square-ish → Drag from direction

    Args:
        layer: LayerEntity to classify

    Returns:
        ClassificationResult with animation type and reason
    """
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        BACKGROUND_COVERAGE_THRESHOLD,
        HORIZONTAL_ASPECT_RATIO_THRESHOLD,
        VERTICAL_ASPECT_RATIO_THRESHOLD,
    )

    from ..scripting_protocol import (
        VIDEO_HEIGHT,
        VIDEO_WIDTH,
        ClassificationResult,
        LayerClassification,
    )
    from ..scripting_protocol import (
        RevealStyle as ActionType,
    )

    category = LayerClassification.calculate_guess_from_name(layer.name)

    # Check manual override from layer name
    if layer.action_hint.value == "[D]":
        return ClassificationResult(
            category=category,
            reveal_style=ActionType.DRAG,
            reason="Manual [D] override",
            direction="top",
        )
    if layer.action_hint.value == "[B]":
        return ClassificationResult(
            category=category,
            reveal_style=ActionType.BRUSH,
            reason="Manual [B] override",
        )

    # Rule 1: Background detection (bottom layer + large coverage)
    canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
    # Use layer bounds for area as LayerEntity has no .area property
    layer_area = layer.bounds.width * layer.bounds.height
    layer_coverage = layer_area / canvas_area if canvas_area > 0 else 0

    if layer.z_index.value == 0 and layer_coverage > BACKGROUND_COVERAGE_THRESHOLD:
        return ClassificationResult(
            category=LayerClassification.BACKGROUND,
            reveal_style=ActionType.NONE,
            reason="Background layer (z=0, >80% coverage)",
        )

    # Rule 2: Texture detection (elongated aspect ratio)
    if layer.bounds.width > 0 and layer.bounds.height > 0:
        aspect_ratio = layer.bounds.width / layer.bounds.height

        if aspect_ratio > HORIZONTAL_ASPECT_RATIO_THRESHOLD:
            return ClassificationResult(
                category=category,
                reveal_style=ActionType.BRUSH,
                reason=f"Horizontal texture (aspect {aspect_ratio:.1f}:1)",
            )
        if aspect_ratio < VERTICAL_ASPECT_RATIO_THRESHOLD:
            return ClassificationResult(
                category=category,
                reveal_style=ActionType.BRUSH,
                reason=f"Vertical texture (aspect 1:{1 / aspect_ratio:.1f})",
            )

    # Rule 3: Default to drag animation with direction based on position
    direction = "top"  # Placeholder, better computed in planning phase
    return ClassificationResult(
        category=category,
        reveal_style=ActionType.DRAG,
        reason="Standard element",
        direction=direction,
    )
