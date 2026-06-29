"""
Module: layer_ordering.py

Tujuan:
    Unsorted PSD layers → Sorted reveal sequence for timelapse

Masalah:
    50+ PSD layers have no inherent reveal order; wrong order breaks visual narrative

Solusi:
    Classifies layers by type (background, structure, fill, detail, text, effect), sorts by priority×z-position×area, returns ordered LayerEntity sequence
"""

from __future__ import annotations

from typing import List

from ..compositor_protocol import (
    BlendMode,
    LayerEntity,
    RevealCategory,
    RevealEntry,
)


def classify_reveal_category(
    layer: LayerEntity,
    canvas_area: int,
) -> RevealCategory:
    """
    Classify a layer into a reveal category based on its properties.

    Logic:
        - Layers covering >60% of canvas → BACKGROUND
        - Layers with blend mode multiply/overlay/screen → EFFECT
        - Layers named with text keywords → TEXT
        - Layers with very small area (<2% canvas) → DETAIL
        - Everything else → FILL (medium priority)

    Args:
        layer: The layer to classify.
        canvas_area: Total canvas area in pixels.

    Returns:
        RevealCategory for this layer.
    """
    # Get layer bounds and compute area
    bounds = getattr(layer, "bounds", None)
    if bounds is None:
        return RevealCategory.FILL

    layer_width = getattr(bounds, "width", 0)
    layer_height = getattr(bounds, "height", 0)
    layer_area = layer_width * layer_height

    coverage = layer_area / max(canvas_area, 1)

    # Large coverage → background
    if coverage > 0.6:
        return RevealCategory.BACKGROUND

    # Check blend mode for effects
    blend = getattr(layer, "blend_mode", BlendMode.NORMAL)
    effect_blends = {
        BlendMode.MULTIPLY,
        BlendMode.SCREEN,
        BlendMode.OVERLAY,
    }
    if blend in effect_blends:
        return RevealCategory.EFFECT

    # Check name for text indicators
    name = getattr(layer, "name", "").lower()
    text_keywords = {"text", "title", "label", "caption", "heading", "type"}
    if any(kw in name for kw in text_keywords):
        return RevealCategory.TEXT

    # Very small → detail
    if coverage < 0.02:
        return RevealCategory.DETAIL

    # Medium coverage → structural or fill
    if coverage > 0.15:
        return RevealCategory.STRUCTURE

    return RevealCategory.FILL


def compute_reveal_sequence(
    layers: List[LayerEntity],
    canvas_width: int,
    canvas_height: int,
) -> List[RevealEntry]:
    """
    Compute the full reveal sequence for a list of PSD layers.

    The algorithm:
        1. Classify each layer into a RevealCategory
        2. Within each category, sort by z-position (bottom first)
        3. Within same z-position, sort by area (larger first)
        4. Assign sequential reveal_index values

    Args:
        layers: All layers from the PSD file.
        canvas_width: Canvas width in pixels.
        canvas_height: Canvas height in pixels.

    Returns:
        Sorted list of RevealEntry objects.
    """
    canvas_area = canvas_width * canvas_height
    entries: List[RevealEntry] = []

    for i, layer in enumerate(layers):
        layer_id_val = str(layer.id) if hasattr(layer, "id") else str(i)
        layer_name = getattr(layer, "name", f"Layer_{i}")

        category = classify_reveal_category(layer, canvas_area)

        # Z-position: use index as fallback
        z_pos = i
        z_layer_attr = getattr(layer, "z_index", None)
        if z_layer_attr is not None:
            z_pos = int(getattr(z_layer_attr, "value", i))

        # Bounds area
        bounds = getattr(layer, "bounds", None)
        area = 0
        if bounds:
            area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)

        entries.append(
            RevealEntry(
                layer_id=layer_id_val,
                layer_name=layer_name,
                category=category,
                z_position=z_pos,
                bounds_area=area,
            )
        )

    # Sort: category priority first, then z-position, then larger area first
    entries.sort(key=lambda e: (e.category.value, e.z_position, -e.bounds_area))

    # Assign reveal indices
    for idx, entry in enumerate(entries):
        entry.reveal_index = idx

    return entries


def get_background_layers(
    sequence: List[RevealEntry],
) -> List[RevealEntry]:
    """Extract only the background layers from a reveal sequence."""
    return [e for e in sequence if e.category == RevealCategory.BACKGROUND]


def get_detail_layers(
    sequence: List[RevealEntry],
) -> List[RevealEntry]:
    """Extract only the detail layers (small elements)."""
    return [e for e in sequence if e.category == RevealCategory.DETAIL]
