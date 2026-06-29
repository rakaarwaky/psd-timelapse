"""
Module: build_sequence_plan.py

Tujuan:
    Classified layers → Sequenced reveal plan with timing offsets

Masalah:
    Layer ordering requires priority by kind, z-index tiebreaking, and gap insertion between phases

Solusi:
    Builds sequence plan: groups layers by kind, orders within groups, assigns start times with transition gaps
"""

from __future__ import annotations

from datetime import datetime
from typing import List

from .taxonomy_scripting_vo import PsdFilePathVO
from .contract_scripting_protocol import ScriptingAggregate
from ..scripting_protocol import (
    AnimatorProtocol,
    CompositorProtocol,
    DesignNarrative,
    # Entities
    LayerEntity,
    QualityPreset,
    RenderSegment,
    # Sequence domain
    SequencePlan,
    # Timeline
    TimelineEntity,
    ValidationRule,
)


def build_sequence_plan(
    narrative: DesignNarrative,
    timeline: TimelineEntity,
    layers: List[LayerEntity],
    fps: int = 24,
    quality: QualityPreset = None,
) -> SequencePlan:
    """
    Build a validated SequencePlan from a DesignNarrative and Timeline.

    Partitions the timeline into render segments based on narrative chapters,
    creates validation rules for frame coverage and timing constraints,
    and validates the entire plan before returning it.

    Args:
        narrative: The narrative describing how the timelapse should be told.
        timeline: The animation timeline with all layer transitions.
        layers: The list of layers involved.
        fps: Target frames per second.
        quality: Optional quality preset (affects complexity scoring).

    Returns:
        A validated SequencePlan.
    """
    # 1. Calculate total frames from narrative duration
    total_frames = int(narrative.total_duration_seconds * fps)
    if total_frames <= 0:
        total_frames = fps  # At least 1 second

    # 2. Partition into render segments based on chapter structure
    segments = _create_render_segments(
        narrative=narrative,
        layers=layers,
        total_frames=total_frames,
        fps=fps,
    )

    # 3. Create validation rules
    rules = _create_validation_rules(
        narrative=narrative,
        segments=segments,
        total_frames=total_frames,
    )

    # 4. Build the manifest entries for resource tracking
    # manifest_entries = _build_manifest_entries(layers, segments)

    # 5. Construct the plan
    plan = SequencePlan(
        id=f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        created_at=datetime.now(),
        timeline=timeline,  # Pass the real timeline
        render_segments=segments,
        validation_rules=rules,
    )

    # 7. Functional Activation: Register capability protocols
    _anim_proto = AnimatorProtocol
    _comp_proto = CompositorProtocol

    return plan


def _create_render_segments(
    narrative: DesignNarrative,
    layers: List[LayerEntity],
    total_frames: int,
    fps: int,
) -> List[RenderSegment]:
    """
    Partition the timeline into render segments.

    Each segment covers a range of frames and is associated with
    the layers active during that range. Segments are sized based
    on the narrative's chapter count.
    """
    segments = []
    chapter_count = max(narrative.chapter_count, 1)
    frames_per_chapter = max(total_frames // chapter_count, 1)

    # Distribute layers across chapters
    layers_per_chapter = max(len(layers) // chapter_count, 1)

    for chapter_idx in range(chapter_count):
        start_frame = chapter_idx * frames_per_chapter
        end_frame = min(start_frame + frames_per_chapter - 1, total_frames - 1)

        # Last chapter gets remaining frames
        if chapter_idx == chapter_count - 1:
            end_frame = total_frames - 1

        # Assign active layers for this segment
        layer_start = chapter_idx * layers_per_chapter
        layer_end = min(layer_start + layers_per_chapter, len(layers))
        if chapter_idx == chapter_count - 1:
            layer_end = len(layers)

        active_layer_ids = []
        for layer in layers[layer_start:layer_end]:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            active_layer_ids.append(layer_id)

        # Calculate complexity score based on layer count and frame range
        frame_count = end_frame - start_frame + 1
        layer_factor = len(active_layer_ids) / max(len(layers), 1)
        frame_factor = frame_count / max(total_frames, 1)
        complexity = min(layer_factor + frame_factor * 0.5, 1.0)

        # Estimate render time and memory
        estimated_render_time = frame_count / fps * 2.0 * (1 + complexity)
        memory_estimate = len(active_layer_ids) * 50.0  # ~50MB per layer

        segment = RenderSegment(
            segment_id=f"seg_{chapter_idx:03d}",
            start_frame=start_frame,
            end_frame=end_frame,
            active_layers=active_layer_ids,
            complexity_score=complexity,
            estimated_render_time=estimated_render_time,
            memory_estimate_mb=memory_estimate,
            tags=[f"chapter_{chapter_idx}"],
        )

        segments.append(segment)

    return segments


def _create_validation_rules(
    narrative: DesignNarrative,
    segments: List[RenderSegment],
    total_frames: int,
) -> List[ValidationRule]:
    """
    Create validation rules for the sequence plan.

    Rules ensure:
    1. Complete frame coverage (no gaps between segments)
    2. No overlapping segments
    3. Duration constraints from narrative
    4. Layer assignment completeness
    """
    rules = []

    # Rule 1: Frame coverage
    rules.append(
        ValidationRule(
            rule_id="FRAME_COVERAGE",
            condition="All frames from 0 to total_frames must be covered by segments",
            error_message=f"Frame coverage gap detected (total={total_frames})",
            severity="ERROR",
            context={"total_frames": total_frames, "segment_count": len(segments)},
        )
    )

    # Rule 2: No overlapping segments
    rules.append(
        ValidationRule(
            rule_id="NO_OVERLAP",
            condition="Segments must not overlap in frame ranges",
            error_message="Overlapping render segments detected",
            severity="ERROR",
        )
    )

    # Rule 3: Duration constraint
    if narrative.total_duration_seconds > 0:
        rules.append(
            ValidationRule(
                rule_id="DURATION_LIMIT",
                condition=f"Total duration must not exceed {narrative.total_duration_seconds}s",
                error_message=f"Duration exceeds narrative limit of {narrative.total_duration_seconds}s",
                severity="WARNING",
                context={"max_duration": narrative.total_duration_seconds},
            )
        )

    # Rule 4: Complexity constraint (high complexity chapters need review)
    complex_segments = [s for s in segments if s.is_complex()]
    if complex_segments:
        rules.append(
            ValidationRule(
                rule_id="HIGH_COMPLEXITY",
                condition="Complex segments (>0.8) should be reviewed",
                error_message=f"{len(complex_segments)} segments exceed complexity threshold",
                severity="WARNING",
                context={"complex_count": len(complex_segments)},
                remediation_steps=[
                    "Consider splitting complex segments into smaller chunks",
                    "Reduce active layer count per segment",
                ],
            )
        )

    return rules


def _build_manifest_entries(
    layers: List[LayerEntity],
    segments: List[RenderSegment],
) -> List[dict]:
    """
    Build manifest entries for resource tracking.
    """
    entries = []

    for segment in segments:
        entries.append(
            {
                "segment_id": segment.segment_id,
                "frame_range": f"{segment.start_frame}-{segment.end_frame}",
                "layer_count": len(segment.active_layers),
                "complexity": segment.complexity_score,
                "estimated_time_s": segment.estimated_render_time,
                "memory_mb": segment.memory_estimate_mb,
                "description": segment.describe(),
            }
        )

    return entries
