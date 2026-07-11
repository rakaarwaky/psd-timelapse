"""
Timeline Pipeline Module

Responsibilities:
- Timeline creation from layers
- Timeline planning with sequencing
- Smart timeline with alternating animations
- Action/camera planning helpers
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from modules.shared.src.scripting.contract_scripting_protocol import (
    DesignNarrative,
    LayerEntity,
    QualityPreset,
    RenderSegment,
    SequencePlan,
    TimelineEntity,
    ValidationRule,
    BrushPathType,
    Duration,
    FrameRate,
    RevealStyle,
    SequencingStrategy,
    ClassificationResult,
    SmartAction,
    TimelineAction,
    WorldId,
    sort_layers_by_z_index,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    INTRO_DURATION,
    HOLD_DURATION,
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    BACKGROUND_COVERAGE_THRESHOLD,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
    PathDirection,
    ActionHint,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer

ActionType = RevealStyleVO


# --- Inlined helpers from capabilities_layer_pipeline ---


def classify_layer(layer: VisualLayer) -> ClassificationResult:
    canvas_area = 1920 * 1080
    layer_area = layer.bounds.width * layer.bounds.height
    layer_coverage = layer_area / canvas_area if canvas_area > 0 else 0

    if layer.z_layer.value == 0 and layer_coverage > BACKGROUND_COVERAGE_THRESHOLD:
        return ClassificationResult(
            category="BACKGROUND",
            reveal_style=ActionType.NONE,
            reason="Background layer (z=0, >80% coverage)",
        )

    if layer.bounds.width > 0 and layer.bounds.height > 0:
        aspect_ratio = layer.bounds.width / layer.bounds.height

        if aspect_ratio > HORIZONTAL_ASPECT_RATIO_THRESHOLD:
            return ClassificationResult(
                category=layer.name.display_name,
                reveal_style=ActionType.BRUSH,
                reason=f"Horizontal texture (aspect {aspect_ratio:.1f}:1)",
            )
        if aspect_ratio < VERTICAL_ASPECT_RATIO_THRESHOLD:
            return ClassificationResult(
                category=layer.name.display_name,
                reveal_style=ActionType.BRUSH,
                reason=f"Vertical texture (aspect 1:{1 / aspect_ratio:.1f})",
            )

    return ClassificationResult(
        category=layer.name.display_name,
        reveal_style=ActionType.DRAG,
        reason="Standard element",
        direction="top",
    )


def get_duration_for_action(action_type: ActionType) -> float:
    if action_type == ActionType.DRAG:
        return DRAG_DURATION
    elif action_type == ActionType.BRUSH:
        return BRUSH_DURATION
    return FADE_DURATION


def get_alternating_action_type(index: int) -> RevealStyleVO:
    if index % 2 == 0:
        return ActionType.BRUSH
    return ActionType.DRAG


def get_path_direction(
    orientation: Orientation, action_type: ActionType
) -> PathDirection:
    is_horizontal = orientation in (Orientation.HORIZONTAL, Orientation.SQUARE)

    if action_type == ActionType.DRAG:
        return PathDirection.VERTICAL if is_horizontal else PathDirection.HORIZONTAL
    else:
        return PathDirection.HORIZONTAL if is_horizontal else PathDirection.VERTICAL


def calculate_start_time(
    strategy: SequencingStrategy, current_time: float, intro_duration: float
) -> float:
    if strategy == SequencingStrategy.PARALLEL:
        return intro_duration
    return current_time


# --- Timeline generator ---


def create_timeline(
    layers: List[LayerEntity],
    strategy: Optional[SequencingStrategy] = None,
    config: Optional[Dict[str, float]] = None,
) -> TimelineEntity:
    if strategy is None:
        strategy = SequencingStrategy.STAGGERED

    fps = 24.0
    total_duration = 0.0
    actions: List[TimelineAction] = []

    for idx, layer in enumerate(layers):
        classification = classify_layer(layer)
        duration = max(
            0.5,
            (getattr(layer, "width", 100) * getattr(layer, "height", 100)) / 250_000,
        )
        start = total_duration if strategy == SequencingStrategy.STAGGERED else 0.0

        actions.append(
            TimelineAction(
                layer_id=str(getattr(layer, "id", idx)),
                start_time=start,
                duration=duration,
                reveal_style=classification.reveal_style,
            )
        )
        total_duration = (
            start + duration
            if strategy == SequencingStrategy.STAGGERED
            else max(total_duration, duration)
        )

    return TimelineEntity(
        timeline_id=f"tl_{id(layers)}",
        duration=Duration(seconds=total_duration),
        frame_rate=FrameRate(fps=fps),
    )


# --- Timeline planner ---


def plan_timeline(
    layers: "list[LayerEntity]",
    classify_fn: "Any",
    strategy: "SequencingStrategy" = None,
) -> "TimelineEntity":
    if strategy is None:
        strategy = SequencingStrategy.STAGGERED

    timeline = TimelineEntity()
    current_time = INTRO_DURATION
    last_action_type = None
    max_end_time = 0.0

    for layer in layers:
        classification = classify_fn(layer)
        action_type = classification.reveal_style
        has_hint = getattr(layer, "action_hint", None) != ActionHint.NONE

        if action_type == RevealStyle.NONE:
            timeline.calculate_add_action(
                TimelineAction(
                    layer_id=layer.id,
                    reveal_style=RevealStyle.NONE,
                    start_time=0.0,
                    duration=0.0,
                    target_position=layer.center,
                )
            )
            continue

        if (
            not has_hint
            and last_action_type == RevealStyle.BRUSH
            and action_type == RevealStyle.BRUSH
        ):
            action_type = RevealStyle.DRAG

        last_action_type = action_type
        duration = get_duration_for_action(action_type)
        start_time = calculate_start_time(strategy, current_time, INTRO_DURATION)

        if strategy != SequencingStrategy.PARALLEL:
            current_time += duration + HOLD_DURATION

        timeline.calculate_add_action(
            TimelineAction(
                layer_id=layer.id,
                reveal_style=action_type,
                start_time=start_time,
                duration=duration,
                target_position=layer.center,
            )
        )
        max_end_time = max(max_end_time, start_time + duration)

    final_duration = max(current_time, max_end_time)
    if final_duration <= 0:
        final_duration = INTRO_DURATION
    object.__setattr__(timeline, "duration", Duration(seconds=final_duration))

    return timeline


# --- Smart timeline ---


def plan_smart_timeline(
    layers: list[LayerEntity],
    analyze_fn: Any,
    canvas_width: int,
    canvas_height: int,
    gap_seconds: float = 0.5,
    exclude_bottom_layer: bool = True,
) -> TimelineEntity:
    timeline = TimelineEntity(world_id=WorldId("mock_world"))

    sorted_layers = sort_layers_by_z_index(layers)
    animatable_layers = [
        layer for layer in sorted_layers if not getattr(layer, "is_group", False)
    ]

    if exclude_bottom_layer and animatable_layers:
        animatable_layers = animatable_layers[1:]

    current_time = 0.0

    for idx, layer in enumerate(animatable_layers):
        if not getattr(layer, "visible", True):
            continue

        analysis = analyze_fn(layer, canvas_width, canvas_height)
        action_type = get_alternating_action_type(idx)
        path_direction = get_path_direction(analysis.orientation, action_type)
        target_pos = getattr(layer, "position", None)

        brush_type = BrushPathType.STRAIGHT

        action = SmartAction(
            layer_id=str(layer.id),
            reveal_style=action_type,
            start_time=current_time,
            duration=analysis.duration,
            target_position=target_pos,
            path_direction=path_direction,
            analysis=analysis.to_dict() if hasattr(analysis, "to_dict") else {},
            brush_path_type=brush_type.value,
        )

        timeline.actions.append(action)
        current_time += analysis.duration + gap_seconds

    object.__setattr__(timeline, "duration", Duration(seconds=current_time))
    return timeline


# --- Sequence plan builder ---


def build_sequence_plan(
    narrative: DesignNarrative,
    timeline: TimelineEntity,
    layers: List[LayerEntity],
    fps: int = 24,
    quality: QualityPreset = None,
) -> SequencePlan:
    total_frames = int(getattr(narrative, "total_duration_seconds", 0.0) * fps)
    if total_frames <= 0:
        total_frames = fps

    segments = _create_render_segments(
        narrative=narrative,
        layers=layers,
        total_frames=total_frames,
        fps=fps,
    )

    rules = _create_validation_rules(
        narrative=narrative,
        segments=segments,
        total_frames=total_frames,
    )

    plan = SequencePlan(
        id=f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        created_at=datetime.now(),
        timeline=timeline,
        render_segments=segments,
        validation_rules=rules,
    )

    return plan


def _create_render_segments(
    narrative: DesignNarrative,
    layers: List[LayerEntity],
    total_frames: int,
    fps: int,
) -> List[RenderSegment]:
    segments = []
    chapter_count = max(getattr(narrative, "chapter_count", 1), 1)
    frames_per_chapter = max(total_frames // chapter_count, 1)
    layers_per_chapter = max(len(layers) // chapter_count, 1)

    for chapter_idx in range(chapter_count):
        start_frame = chapter_idx * frames_per_chapter
        end_frame = min(start_frame + frames_per_chapter - 1, total_frames - 1)

        if chapter_idx == chapter_count - 1:
            end_frame = total_frames - 1

        layer_start = chapter_idx * layers_per_chapter
        layer_end = min(layer_start + layers_per_chapter, len(layers))
        if chapter_idx == chapter_count - 1:
            layer_end = len(layers)

        active_layer_ids = []
        for layer in layers[layer_start:layer_end]:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            active_layer_ids.append(layer_id)

        frame_count = end_frame - start_frame + 1
        layer_factor = len(active_layer_ids) / max(len(layers), 1)
        frame_factor = frame_count / max(total_frames, 1)
        complexity = min(layer_factor + frame_factor * 0.5, 1.0)

        estimated_render_time = frame_count / fps * 2.0 * (1 + complexity)
        memory_estimate = len(active_layer_ids) * 50.0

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
    rules = []

    rules.append(
        ValidationRule(
            rule_id="FRAME_COVERAGE",
            condition="All frames from 0 to total_frames must be covered by segments",
            error_message=f"Frame coverage gap detected (total={total_frames})",
            severity="ERROR",
            context={"total_frames": total_frames, "segment_count": len(segments)},
        )
    )

    rules.append(
        ValidationRule(
            rule_id="NO_OVERLAP",
            condition="Segments must not overlap in frame ranges",
            error_message="Overlapping render segments detected",
            severity="ERROR",
        )
    )

    if getattr(narrative, "total_duration_seconds", 0.0) > 0:
        rules.append(
            ValidationRule(
                rule_id="DURATION_LIMIT",
                condition=f"Total duration must not exceed {narrative.total_duration_seconds}s",
                error_message=f"Duration exceeds narrative limit of {narrative.total_duration_seconds}s",
                severity="WARNING",
                context={"max_duration": narrative.total_duration_seconds},
            )
        )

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
