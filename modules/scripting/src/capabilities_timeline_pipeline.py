"""
Purpose: Timeline creation from layers, sequencing planning, and alternating animation helpers.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from typing import Dict, List, Optional

from modules.shared.src.scripting.contract_timeline_pipeline_protocol import TimelinePipelineProtocol
from modules.shared.src.common.taxonomy_common_vo import (
    QualityPreset,
    Duration,
    FrameRate,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    DesignNarrative,
    SequencePlan,
    SequencingStrategy,
    EasingFunction,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ValidationRule,
)
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import (
    RenderSegment,
    TimelineEntity,
    TimelineAction,
    SmartAction,
    BrushPathType,
    ViewportEntity,
    CameraAction,
    CameraType,
)
from modules.shared.src.scripting.contract_timeline_builder_protocol import TimelineBuilderProtocol
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassifiedLayer,
    ClassificationResult,
    LayerAnalysis,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import (
    WorldEntity,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    INTRO_DURATION,
    HOLD_DURATION,
    DRAG_DURATION,
    BRUSH_DURATION,
    FADE_DURATION,
    OUTRO_DURATION,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    DEFAULT_FPS,
    OPPOSITE,
    AXIS_POOL,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    RevealStyleVO,
    FrameRatePresetVO,
    LayerCountVO,
    SequenceIndexVO,
    CanvasWidthVO,
    CanvasHeightVO,
    DirectionVO,
    SegmentIdVO,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    ActionHint,
    Orientation,
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import AlgorithmicTemperament
from typing import Callable

import secrets

from modules.shared.src.common.taxonomy_base_vo import ZLayer

ActionType = RevealStyleVO

_ClfFn = Callable[[LayerEntity], ClassificationResult]


class TimelinePipeline(TimelineBuilderProtocol, TimelinePipelineProtocol):
    # --- Private helpers ---

    @staticmethod
    def _axis_key(motion: str) -> tuple:
        """Group key for alternation: diagonals all share one pool."""
        if motion == "diagonal":
            return ("diagonal",)
        return (motion,)

    @staticmethod
    def _random_source(motion: str) -> str:
        """Initial (first animated layer) source direction, random per axis."""
        pool = AXIS_POOL.get(motion, ("top", "bottom"))
        return secrets.choice(pool)

    @staticmethod
    def _motion_from_source(source: str) -> str:
        """DRAG travels along the axis of its entry edge.

        top/bottom entry -> vertical travel; left/right entry -> horizontal travel;
        diagonal corners -> diagonal travel.
        """
        if source in ("top", "bottom"):
            return "vertical"
        if source in ("left", "right"):
            return "horizontal"
        return "diagonal"

    # --- Timeline generator ---

    @staticmethod
    # [Public] Instantiates a timeline entity containing sequenced action nodes for each layer.
    def create_timeline(
        layers: List[LayerEntity],
        classify_fn: _ClfFn,
        strategy: Optional[SequencingStrategy] = None,
        config: Optional[Dict[str, float]] = None,
        calculate_duration_fn: Optional[Callable[..., float]] = None,
    ) -> TimelineEntity:
        if strategy is None:
            strategy = SequencingStrategy.STAGGERED

        fps = 24.0
        total_duration = 0.0
        actions: List[TimelineAction] = []

        # Bottom -> top processing: ZLayer.value is BOTTOM(-1)..TOPMOST(2), so
        # ascending sort yields bottom -> top. Background (z=BOTTOM) stays in
        # the manifest as a static layer but is not animated.
        ordered = sorted(
            layers,
            key=lambda lyr: getattr(lyr, "z_layer", ZLayer.MIDDLE).value,
        )

        last_source: dict = {}  # axis key -> previous source

        for idx, layer in enumerate(ordered):
            if getattr(layer, "z_layer", None) == ZLayer.BOTTOM:
                # Static background: present in manifest, no motion/animation.
                actions.append(
                    TimelineAction(
                        layer_id=str(layer.id),
                        start_time=0.0,
                        duration=total_duration,
                        reveal_style=ActionType.NONE,
                        motion="",
                        source_direction="",
                    )
                )
                continue

            classification = classify_fn(layer)
            if calculate_duration_fn is not None:
                duration = calculate_duration_fn(
                    layer, CanvasWidthVO(value=VIDEO_WIDTH), CanvasHeightVO(value=VIDEO_HEIGHT)
                )
            else:
                duration = DRAG_DURATION
            start = total_duration if strategy == SequencingStrategy.STAGGERED else 0.0

            motion = getattr(classification, "motion", "") or "vertical"
            axis = TimelinePipeline._axis_key(motion)
            prev = last_source.get(axis)
            source = TimelinePipeline._random_source(motion) if prev is None else OPPOSITE[prev]
            last_source[axis] = source

            # DRAG travels along the axis of its entry edge; BRUSH follows the
            # object's elongation axis (already set on classification.motion).
            if classification.reveal_style == ActionType.DRAG:
                motion = TimelinePipeline._motion_from_source(source)

            actions.append(
                TimelineAction(
                    layer_id=str(layer.id),
                    start_time=start,
                    duration=duration,
                    reveal_style=classification.reveal_style,
                    motion=motion,
                    source_direction=source,
                )
            )
            total_duration = (
                start + duration
                if strategy == SequencingStrategy.STAGGERED
                else max(total_duration, duration)
            )

        return TimelineEntity(
            timeline_id=f"tl_{id(layers)}",
            duration=total_duration,
            frame_rate=fps,
            actions=actions,
        )

    # --- Timeline planner ---

    @staticmethod
    # [Public] Plans a sequenced timeline using an external classifier function.
    def plan_timeline(
        layers: "list[LayerEntity]",
        classify_fn: _ClfFn,
        strategy: Optional[SequencingStrategy] = None,
    ) -> "TimelineEntity":
        if strategy is None:
            strategy = SequencingStrategy.STAGGERED

        timeline = TimelineEntity()
        current_time = INTRO_DURATION
        last_action_type: ActionType | None = None
        max_end_time = 0.0

        for layer in layers:
            classification = classify_fn(layer)
            action_type: ActionType = classification.reveal_style
            has_hint = getattr(layer, "action_hint", None) != ActionHint.NONE

            if action_type == ActionType.NONE:
                timeline.calculate_add_action(
                    TimelineAction(
                        layer_id=str(layer.id),
                        reveal_style=ActionType.NONE,
                        start_time=0.0,
                        duration=0.0,
                        target_position=layer.center,
                    )
                )
                continue

            if (
                not has_hint
                and last_action_type == ActionType.BRUSH
                and action_type == ActionType.BRUSH
            ):
                action_type = ActionType.DRAG

            last_action_type = action_type
            duration = TimelinePipeline.get_duration_for_action(action_type)
            duration_seconds = duration.seconds
            start_time = TimelinePipeline.calculate_start_time(
                strategy, current_time, Duration(seconds=INTRO_DURATION)
            )

            if strategy != SequencingStrategy.PARALLEL:
                current_time += duration_seconds + HOLD_DURATION

            timeline.calculate_add_action(
                TimelineAction(
                    layer_id=str(layer.id),
                    reveal_style=action_type,
                    start_time=start_time,
                    duration=duration_seconds,
                    target_position=layer.center,
                )
            )
            max_end_time = max(max_end_time, start_time + duration_seconds)

        final_duration = max(current_time, max_end_time)
        if final_duration <= 0:
            final_duration = INTRO_DURATION
        object.__setattr__(timeline, "duration", final_duration)

        return timeline

    # --- Smart timeline ---

    @staticmethod
    # [Public] Plans an advanced timeline with analysis-driven dynamic layer durations.
    def plan_smart_timeline(
        layers: list[LayerEntity],
        analyze_fn: Callable[[LayerEntity, int, int], LayerAnalysis],
        canvas_width: int,
        canvas_height: int,
        gap_seconds: float = 0.5,
        exclude_bottom_layer: bool = True,
    ) -> TimelineEntity:
        timeline = TimelineEntity(world_id="mock_world")

        sorted_layers = TimelinePipeline.sort_layers_by_z_index(layers)
        entity_layers = [layer for layer in sorted_layers if isinstance(layer, LayerEntity)]
        animatable_layers = [
            layer for layer in entity_layers if not getattr(layer, "is_group", False)
        ]

        if exclude_bottom_layer and animatable_layers:
            animatable_layers = animatable_layers[1:]

        current_time = 0.0

        for idx, layer in enumerate(animatable_layers):
            if not getattr(layer, "visible", True):
                continue

            analysis = analyze_fn(layer, canvas_width, canvas_height)
            action_type = TimelinePipeline.get_alternating_action_type(idx)
            path_direction = TimelinePipeline.get_path_direction(analysis.orientation, action_type)
            target_pos = layer.center

            brush_type = BrushPathType.STRAIGHT

            action = SmartAction(
                layer_id=str(layer.id),
                reveal_style=action_type,
                start_time=current_time,
                duration=analysis.duration,
                target_position=target_pos,
                path_direction=DirectionVO(value=str(path_direction.value)),
                analysis=analysis.to_dict() if hasattr(analysis, "to_dict") else {},
                brush_path_type=brush_type,
            )

            timeline.actions.append(action)
            current_time += analysis.duration + gap_seconds

        object.__setattr__(timeline, "duration", current_time)
        return timeline

    # --- Sequence plan builder ---

    @staticmethod
    # [Public] Builds a complete sequence plan structure combining timeline, segments, and validation rules.
    def build_sequence_plan(
        narrative: DesignNarrative,
        timeline: TimelineEntity,
        layers: List[LayerEntity],
        fps: int = 24,
        quality: Optional[QualityPreset] = None,
    ) -> SequencePlan:
        total_frames = int(getattr(narrative, "total_duration_seconds", 0.0) * fps)
        if total_frames <= 0:
            total_frames = fps

        segments = TimelinePipeline._create_render_segments(
            narrative=narrative,
            layers=layers,
            total_frames=total_frames,
            fps=fps,
        )

        rules = TimelinePipeline._create_validation_rules(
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

    @staticmethod
    # [Helper] Divides layers and frame ranges into sequential render segment chapters.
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
                segment_id=SegmentIdVO(f"seg_{chapter_idx:03d}"),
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

    @staticmethod
    # [Helper] Generates validation constraints for timeline coverage and durations.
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

    # --- Camera helpers ---

    @staticmethod
    # [Public] Plans a smooth camera transition target position and viewport zoom state.
    def plan_smooth_camera_move(
        source: ViewportEntity,
        target: WorldEntity,
        camera_type: CameraType = CameraType.FREE,
        duration: Duration = Duration(seconds=2.0),
    ) -> CameraAction:
        target_id = str(getattr(target, "id", "world_zero"))

        return CameraAction(
            target_id=target_id,
            action_type=f"move_{camera_type.name.lower()}",
            duration=duration.seconds,
            easing=EasingFunction.EASE_IN_OUT,
            metadata={
                "source_viewport": str(getattr(source, "id", "default")),
                "camera_depth": "calculated_z",
            },
        )

    @staticmethod
    # [Public] Calculates auto viewport dimensions centered around a world entity.
    def calculate_viewport_bounds(world: WorldEntity) -> ViewportEntity:
        return ViewportEntity(
            id="auto_viewport",
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
        )

    # --- Frame rate helpers ---

    @staticmethod
    # [Public] Sanitizes and resolves a frame rate value to a FrameRate object.
    def resolve_frame_rate(fps: FrameRate | str) -> FrameRate:
        fps_val: float | str = fps.fps if isinstance(fps, FrameRate) else fps
        try:
            fps_val = float(fps_val)
        except (TypeError, ValueError):
            fps_val = 24.0
        return FrameRate(fps=max(1.0, fps_val))

    @staticmethod
    # [Public] Resolves a standard named preset string to a FrameRate.
    def resolve_preset(preset: FrameRatePresetVO) -> FrameRate:
        preset_str = str(getattr(preset, "value", preset))
        presets = {
            "film": 24,
            "pal": 25,
            "ntsc": 30,
            "smooth": 60,
        }
        fps_val = presets.get(preset_str.strip().lower(), 30)
        return FrameRate(fps=float(fps_val))

    @staticmethod
    # [Public] Converts frame count to seconds under the given frame rate.
    def calculate_to_seconds(frame_count: LayerCountVO, rate: FrameRate) -> Duration:
        count_val = frame_count.value
        if hasattr(rate, "duration_for_frames"):
            return Duration(seconds=rate.duration_for_frames(count_val))
        fps = getattr(rate, "fps", 24.0)
        return Duration(seconds=count_val / fps if fps > 0 else 0.0)

    @staticmethod
    # [Public] Converts duration in seconds to frame count.
    def calculate_to_frames(duration: Duration, rate: FrameRate) -> LayerCountVO:
        dur_val = duration.seconds
        if hasattr(rate, "frames_for_duration"):
            return LayerCountVO(value=rate.frames_for_duration(dur_val))
        fps = getattr(rate, "fps", 24.0)
        return LayerCountVO(value=int(dur_val * fps))

    # --- Build protocol ---

    # [Public] Implements standard build protocol returning timeline.
    def build(
        self,
        narrative: DesignNarrative,
        classified_layers: List[ClassifiedLayer],
        calculate_duration_fn: Optional[Callable[..., float]] = None,
        temperament: Optional[AlgorithmicTemperament] = None,
    ) -> TimelineEntity:
        if temperament is not None:
            narrative = replace(narrative, temperament=temperament)
        if not classified_layers:
            return TimelineEntity(frame_rate=DEFAULT_FPS, duration=0.0, actions=[])

        fps = DEFAULT_FPS
        if narrative and hasattr(narrative, "temperament") and narrative.temperament:
            speed_mult = getattr(narrative.temperament, "speed_multiplier", 1.0)
        else:
            speed_mult = 1.0

        actions: List[TimelineAction] = []
        current_time = INTRO_DURATION

        for classified_layer in classified_layers:
            layer = classified_layer.layer
            layer_id = str(layer.id) if hasattr(layer, "id") else "unknown"

            reveal_style = classified_layer.reveal_style

            if calculate_duration_fn is not None:
                base_duration = calculate_duration_fn(
                    layer, CanvasWidthVO(value=VIDEO_WIDTH), CanvasHeightVO(value=VIDEO_HEIGHT)
                )
            else:
                base_duration = DRAG_DURATION
            duration = base_duration / speed_mult if speed_mult > 0 else base_duration

            actions.append(
                TimelineAction(
                    layer_id=layer_id,
                    start_time=current_time,
                    duration=duration,
                    reveal_style=reveal_style,
                )
            )
            current_time += duration + HOLD_DURATION

        return TimelineEntity(
            frame_rate=fps,
            duration=current_time,
            actions=actions,
        )

    # --- Local Helpers ---

    @staticmethod
    # [Helper] Sorts layers in ascending order based on their z-index value.
    def sort_layers_by_z_index(
        layers: Sequence[LayerEntity | VisualLayer],
    ) -> List[LayerEntity | VisualLayer]:
        return sorted(layers, key=lambda layer: layer.z_index.value)

    @staticmethod
    # [Helper] Estimates total timeline duration for a given layer count and sequencing strategy.
    def estimate_duration(
        layer_count: LayerCountVO | int, strategy: SequencingStrategy
    ) -> float:
        raw_layer_count = (
            layer_count.value if isinstance(layer_count, LayerCountVO) else layer_count
        )
        avg_duration = (DRAG_DURATION + BRUSH_DURATION) / 2

        if strategy == SequencingStrategy.PARALLEL:
            return INTRO_DURATION + avg_duration + OUTRO_DURATION
        else:
            return (
                INTRO_DURATION
                + raw_layer_count * (avg_duration + HOLD_DURATION)
                + OUTRO_DURATION
            )

    @staticmethod
    # [Helper] Gets the configured animation duration for a specific action type.
    def get_duration_for_action(action_type: ActionType) -> Duration:
        if action_type == ActionType.DRAG:
            return Duration(seconds=DRAG_DURATION)
        elif action_type == ActionType.BRUSH:
            return Duration(seconds=BRUSH_DURATION)
        return Duration(seconds=FADE_DURATION)

    @staticmethod
    # [Helper] Alternates between BRUSH and DRAG action types based on layer index parity.
    def get_alternating_action_type(index: SequenceIndexVO | int) -> ActionType:
        raw_index = index.value if isinstance(index, SequenceIndexVO) else index
        if raw_index % 2 == 0:
            return ActionType.BRUSH
        return ActionType.DRAG

    @staticmethod
    # [Helper] Resolves path direction based on physical layer orientation and action type.
    def get_path_direction(
        orientation: Orientation, action_type: ActionType
    ) -> PathDirection:
        is_horizontal = orientation in (Orientation.HORIZONTAL, Orientation.SQUARE)

        if action_type == ActionType.DRAG:
            return PathDirection.VERTICAL if is_horizontal else PathDirection.HORIZONTAL
        else:
            return PathDirection.HORIZONTAL if is_horizontal else PathDirection.VERTICAL

    @staticmethod
    # [Helper] Calculates animation start time offset according to sequencing strategy.
    def calculate_start_time(
        strategy: SequencingStrategy,
        current_time: Duration | float,
        intro_duration: Duration | float,
    ) -> float:
        raw_current_time = (
            current_time.seconds
            if isinstance(current_time, Duration)
            else current_time
        )
        raw_intro_duration = (
            intro_duration.seconds
            if isinstance(intro_duration, Duration)
            else intro_duration
        )
        if strategy == SequencingStrategy.PARALLEL:
            return raw_intro_duration
        return raw_current_time
