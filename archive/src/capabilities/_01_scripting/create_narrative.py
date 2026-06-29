"""
Module: create_narrative.py

Tujuan:
    Timeline + Layers → DesignNarrative with action hints

Masalah:
    A flat timeline lacks storytelling; viewers need visual rhythm and pacing

Solusi:
    Generates narrative structure with intro, body, and outro phases, assigns emotional weight per layer
"""

from __future__ import annotations

from typing import Dict, List, Optional

from src.core._02_capabilities._01_scripting._01_analysis.resolve_legacy_narrative_mode import (
    resolve_legacy_narrative_mode,
)

from ..scripting_protocol import (
    DEFAULT_ACTION_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
    ClassificationResult,
    # Narrative domain
    DesignNarrative,
    # Entities
    LayerEntity,
    NarrativePerspective,
    # PSD
    ScriptDirectorConfig,
    SimulationMode,
)


def create_narrative(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
    simulation_mode: SimulationMode | str = SimulationMode.METHODICAL_CONSTRUCTION,
    config: Optional[ScriptDirectorConfig] = None,
) -> DesignNarrative:
    """
    Generate a DesignNarrative from analyzed layer data.

    This determines the "screenplay" for the timelapse: how complex it is,
    what perspective to use, how long it should be, and what tags to apply.

    Args:
        layers: List of all layers in the PSD.
        classifications: Dict mapping layer_id -> ClassificationResult.
        simulation_mode: The behavioral pattern for reconstruction.
        config: Optional director configuration.

    Returns:
        A DesignNarrative value object ready for sequence planning.
    """
    # Normalize legacy narrative mode inputs before running business logic.
    resolved_mode = resolve_legacy_narrative_mode(simulation_mode)

    # 1. Analyze layer complexity to determine perspective
    perspective = _determine_perspective(layers, classifications)

    # 2. Calculate chapter structure
    chapters = _calculate_chapters(layers, classifications)
    chapter_count = len(chapters)

    # 3. Estimate total duration using pacing bias
    pacing_bias = resolved_mode.get_pacing_bias()
    raw_duration = _estimate_raw_duration(layers, classifications)
    adjusted_duration = raw_duration / pacing_bias  # Faster modes = shorter duration

    # Add intro/outro
    total_duration = INTRO_DURATION + adjusted_duration + OUTRO_DURATION

    # 4. Generate tags from content analysis
    tags = _generate_tags(layers, classifications, resolved_mode)

    # 5. Build narrative decisions for key moments
    narrative_description = _describe_narrative(
        layers, classifications, resolved_mode, perspective
    )

    # 6. Construct the narrative
    narrative = DesignNarrative(
        title=f"Timelapse: {len(layers)} Layers ({resolved_mode.value})",
        perspective=perspective,
        simulation_mode=resolved_mode,
        chapter_count=chapter_count,
        total_duration_seconds=total_duration,
        tags=tags,
        description=narrative_description,
        author="ScriptingDirector",
    )

    return narrative


def _determine_perspective(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
) -> NarrativePerspective:
    """
    Choose the best narrative perspective based on content analysis.

    Heuristics:
    - Many small layers with varied types → TECHNICAL (detailed breakdown)
    - Few large layers → CREATIVE (broad artistic flow)
    - Very simple structure → BUSINESS (efficiency overview)
    """
    layer_count = len(layers)
    unique_types = set()

    for layer_id, result in classifications.items():
        unique_types.add(result.reveal_style)

    type_diversity = len(unique_types)

    if layer_count > 20 and type_diversity > 3:
        return NarrativePerspective.TECHNICAL
    elif layer_count <= 5:
        return NarrativePerspective.BUSINESS
    else:
        return NarrativePerspective.CREATIVE


def _calculate_chapters(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
) -> List[Dict]:
    """
    Divide layers into logical chapters based on content type and z-order.

    Each chapter groups related layers that should be revealed together
    or in sequence. Background layers start Chapter 1, then content layers
    are grouped by proximity.
    """
    chapters = []
    current_chapter_layers = []
    current_content_type = None

    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
        classification = classifications.get(layer_id)

        if classification is None:
            current_chapter_layers.append(layer)
            continue

        content_type = getattr(classification, "category", None)

        # Start a new chapter on content type change
        if content_type != current_content_type and current_chapter_layers:
            chapters.append(
                {
                    "layers": current_chapter_layers,
                    "content_type": current_content_type,
                }
            )
            current_chapter_layers = []

        current_content_type = content_type
        current_chapter_layers.append(layer)

    # Final chapter
    if current_chapter_layers:
        chapters.append(
            {
                "layers": current_chapter_layers,
                "content_type": current_content_type,
            }
        )

    # Ensure at least 1 chapter
    if not chapters:
        chapters.append({"layers": layers, "content_type": None})

    return chapters


def _estimate_raw_duration(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
) -> float:
    """
    Estimate raw animation duration in seconds based on layer count and types.
    """
    total = 0.0

    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
        classification = classifications.get(layer_id)

        if classification is None:
            total += DEFAULT_ACTION_DURATION
            continue

        # Background layers get a hold, other layers get action duration
        reveal = classification.reveal_style
        if hasattr(reveal, "value") and reveal.value == "none":
            total += HOLD_DURATION
        else:
            total += DEFAULT_ACTION_DURATION

    return max(total, 1.0)  # Minimum 1 second


def _generate_tags(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
    mode: SimulationMode,
) -> List[str]:
    """
    Generate metadata tags describing the narrative content.
    """
    tags = [f"mode:{mode.value}"]

    layer_count = len(layers)
    if layer_count > 30:
        tags.append("complexity:high")
    elif layer_count > 10:
        tags.append("complexity:medium")
    else:
        tags.append("complexity:low")

    # Check if reordering is allowed
    if mode.allows_reordering:
        tags.append("reordering:enabled")

    # Content type tags
    has_background = False
    has_brush = False
    for result in classifications.values():
        reveal_name = getattr(result.reveal_style, "name", str(result.reveal_style))
        if reveal_name == "NONE":
            has_background = True
        elif reveal_name == "BRUSH":
            has_brush = True

    if has_background:
        tags.append("content:has_background")
    if has_brush:
        tags.append("content:has_brush_layers")

    return tags


def _describe_narrative(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
    mode: SimulationMode,
    perspective: NarrativePerspective,
) -> str:
    """
    Generate a human-readable description of the narrative.
    """
    parts = [
        f"A {mode.describe().lower().rstrip('.')} narrative",
        f"from a {perspective.describe().lower().rstrip('.')} perspective",
        f"covering {len(layers)} design layers",
    ]

    if perspective.features_tool_overlays:
        parts.append("with tool overlay annotations")

    if perspective.features_code_hints:
        parts.append("and technical code hints")

    return ", ".join(parts) + "."
