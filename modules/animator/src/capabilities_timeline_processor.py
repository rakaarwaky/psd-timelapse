"""Module: capabilities_timeline_processor.py"""
import math
import time
from typing import Iterator, List, Optional

from modules.shared.src.common.taxonomy_common_vo import (
    BlendMode,
    Duration,
    FrameRate,
    RevealStyle,
    Vector2,
)
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort,
    RendererPort,
    TimePort,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import (
    Timeline,
    TimelineAction,
)
from modules.shared.src.common.taxonomy_base_vo import ToolType
from modules.shared.src.animator.contract_timeline_processor_protocol import (
    TimelineProcessorProtocol,
)

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    ActionCategory,
    AnimationController,
    AnimationPlan,
    AnimatorConfig,
    AnimatorEntity,
    BrushCursorData,
    BrushPathType,
    LayerAnimState,
    LayerEntity,
    LayerTiming,
    PolicyDiscreteActionSequencing,
    Pressure,
    RenderFrame,
    SmartAction,
    TemporalEnforcerState,
    TemporalEvent,
    TemporalViolationType,
    TimelineAggregate,
    ViewportDimension,
    VisibilityState,
    WorldId,
)


class TimelineProcessor(TimelineProcessorProtocol):

    # [Public] Transform an AnimationPlan (intents) into a TimelineAggregate (scheduled actions)
    @staticmethod
    def calculate_timeline(
        plan: AnimationPlan, world_id: WorldId, validate_causality: bool = True
    ) -> TimelineAggregate:
        timeline = TimelineAggregate(world_id=world_id)
        timeline.duration = plan.duration
        timeline.frame_rate = FrameRate(fps=float(plan.frame_rate))
        for layer_id, path in plan.motion_paths.items():
            action = TimelineAction(
                layer_id=layer_id,
                reveal_style=RevealStyle.BRUSH,
                start_time=0.0,
                duration=path.duration.total_seconds(),
                target_position=path.keyframes[-1].values.get("position")
                if getattr(path, "keyframes", None)
                else None,
            )
            timeline.actions.append(action)
        _legacy_timeline = Timeline()
        _smart = SmartAction(
            layer_id="dummy", reveal_style=RevealStyle.DRAG, start_time=0.0, duration=0.0
        )
        return timeline

    # [Public] Analyze layers and prepare animation action descriptors
    @staticmethod
    def prepare_timeline_actions(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        action_sequencing: PolicyDiscreteActionSequencing = None,
    ) -> List[dict[str, object]]:
        actions = []
        for idx, layer in enumerate(layers):
            if not layer.visible:
                continue
            category = TimelineProcessor._classify_action_category(layer, canvas_width, canvas_height)
            tool = TimelineProcessor._determine_tool_type(layer, category)
            cursor_data = None
            if tool == ToolType.BRUSH:
                cursor_data = TimelineProcessor._build_brush_cursor_data(layer, canvas_width, canvas_height)
            blend = TimelineProcessor._get_blend_mode(layer)
            visibility = VisibilityState.HIDDEN if idx > 0 else VisibilityState.VISIBLE
            path_dir = TimelineProcessor._determine_path_direction(layer, canvas_width, canvas_height)
            action_desc = {
                "layer_id": str(layer.id) if hasattr(layer, "id") else str(idx),
                "category": category,
                "tool": tool,
                "brush_cursor": cursor_data,
                "blend_mode": blend,
                "initial_visibility": visibility,
                "path_direction": path_dir,
                "concerns": TimelineProcessor._list_applicable_concerns(layer, category),
            }
            actions.append(action_desc)
        return actions

    # [Public] Calculate timing for every layer in the PSD
    @staticmethod
    def calculate_layer_timings(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        fps: int = 30,
        min_reveal_seconds: float = 0.5,
        max_reveal_seconds: float = 8.0,
        hold_seconds: float = 0.2,
    ) -> List[LayerTiming]:
        hold_frames = max(1, int(hold_seconds * fps))
        timings: List[LayerTiming] = []
        for i, layer in enumerate(layers):
            layer_id = str(layer.id) if hasattr(layer, "id") else str(i)
            layer_name = getattr(layer, "name", f"Layer_{i}")
            complexity = TimelineProcessor.compute_complexity_score(layer, canvas_width, canvas_height)
            category = TimelineProcessor.determine_action_category(layer, complexity)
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

    # [Public] Compute total video duration in seconds from layer timings
    @staticmethod
    def compute_total_duration(
        timings: List[LayerTiming],
        fps: int = 30,
    ) -> Duration:
        total_frames = sum(t.total_frames for t in timings)
        return Duration(seconds=total_frames / max(fps, 1))

    # [Public] Compute a 0.0-1.0 complexity score for a layer
    @staticmethod
    def compute_complexity_score(
        layer: LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> float:
        bounds = getattr(layer, "bounds", None)
        if bounds is None:
            return 0.1
        w = max(getattr(bounds, "width", 1), 1)
        h = max(getattr(bounds, "height", 1), 1)
        x = getattr(bounds, "x", 0)
        y = getattr(bounds, "y", 0)
        canvas_area = max(canvas_width * canvas_height, 1)
        layer_area = w * h
        coverage = min(layer_area / canvas_area, 1.0)
        aspect = max(w, h) / min(w, h)
        aspect_factor = min((aspect - 1.0) / 4.0, 1.0)
        cx = x + w / 2
        cy = y + h / 2
        dx = abs(cx - canvas_width / 2) / max(canvas_width / 2, 1)
        dy = abs(cy - canvas_height / 2) / max(canvas_height / 2, 1)
        center_offset = math.sqrt(dx * dx + dy * dy) / math.sqrt(2)
        score = (coverage * 0.5) + (aspect_factor * 0.2) + (center_offset * 0.3)
        return max(0.05, min(score, 1.0))

    # [Public] Determine the action category for a layer
    @staticmethod
    def determine_action_category(
        layer: LayerEntity,
        complexity: float,
    ) -> ActionCategory:
        name = getattr(layer, "name", "").lower()
        if "group" in name or "folder" in name:
            return ActionCategory.STRUCTURAL
        if complexity > 0.6:
            return ActionCategory.PAINT
        elif complexity > 0.3:
            return ActionCategory.DRAG
        else:
            return ActionCategory.TRANSFORM

    # [Public] Create temporal enforcer state
    @staticmethod
    def create_temporal_enforcer_state() -> TemporalEnforcerState:
        return TemporalEnforcerState(
            event_log=[],
            current_frame=0,
            causality_violations=[],
        )

    # [Public] Record an event if it doesn't violate causality
    @staticmethod
    def record_event(state: TemporalEnforcerState, event: TemporalEvent) -> bool:
        if event.frame_number != state.current_frame + 1:
            TimelineProcessor._log_violation(
                state,
                TemporalViolationType.FRAME_SKIP,
                f"Frame {event.frame_number} not sequential after {state.current_frame}",
            )
            return False
        if event.cause_event_id:
            cause_exists = False
            for e in state.event_log:
                if e.effect_ids and event.cause_event_id in e.effect_ids:
                    cause_exists = True
                    break
            if not cause_exists:
                TimelineProcessor._log_violation(
                    state,
                    TemporalViolationType.EFFECT_BEFORE_CAUSE,
                    f"Effect references non-existent cause: {event.cause_event_id}",
                )
                return False
        if TimelineProcessor._detect_circular_dependency(state, event):
            TimelineProcessor._log_violation(
                state,
                TemporalViolationType.CIRCULAR_DEPENDENCY,
                f"Circular dependency detected with event: {event.event_type}",
            )
            return False
        state.event_log.append(event)
        state.current_frame = event.frame_number
        return True

    # [Public] Get all events that frame depends on
    @staticmethod
    def get_frame_dependencies(
        state: TemporalEnforcerState, frame_num: int
    ) -> List[TemporalEvent]:
        if frame_num <= 0:
            return []
        dependencies = []
        for event in state.event_log:
            if event.frame_number < frame_num and event.effect_ids:
                dependencies.append(event)
        return dependencies

    # [Utility] Describe module
    @staticmethod
    def describe_module() -> str:
        return """
    Temporal Engine Module
    ----------------------
    Provides core value objects and logic for time-based animation.
    Components:
    - Keyframes: Discrete points in time with values.
    - MotionPaths: Sequences of keyframes defining movement.
    - AnimationCurves: Mathematical property interpolation.
    - AnimationPlan: Orchestration of multiple paths.
    - TemporalState: Snapshot of the system at a specific time.
    """

    # [Public] Initialize layer state
    @staticmethod
    def initialize_layer_state(layer: object) -> LayerAnimState:
        if isinstance(layer, str):
            return LayerAnimState(position=Vector2(0, 0), opacity=1.0, visible=True)
        opacity_val = (
            layer.opacity.value if hasattr(layer.opacity, "value") else float(layer.opacity)
        )
        return LayerAnimState(
            position=layer.position,
            opacity=opacity_val,
            visible=layer.visible,
            bounds=layer.bounds,
        )

    # [Public] Iterate layer states
    @staticmethod
    def iterate_layer_states(
        layer: LayerEntity,
        timeline_info: dict[str, object],
        controller: object,
    ) -> Iterator[RenderFrame]:
        start_frame = timeline_info.get("start_frame", 0)
        end_frame = timeline_info.get("end_frame", 100)
        total_frames = timeline_info.get("total_frames", 100)
        action = timeline_info.get("action")
        duration_frames = end_frame - start_frame
        last_active_state: LayerAnimState | None = None
        for frame in range(total_frames):
            if frame < start_frame:
                yield RenderFrame(
                    frame_number=frame,
                    layer_id=layer.id,
                    state=None,
                    image=None,
                    frame_type="blank",
                )
                continue
            progress = 0.0
            if action and duration_frames > 0:
                raw_progress = (frame - start_frame) / duration_frames
                progress = max(0.0, min(1.0, raw_progress))
                controller.update(action, progress)
            state = controller.get_layer_state(layer.id)
            if frame > end_frame:
                yield RenderFrame(
                    frame_number=frame,
                    layer_id=layer.id,
                    state=last_active_state or state,
                    image=None,
                    frame_type="hold",
                )
            else:
                last_active_state = state
                yield RenderFrame(
                    frame_number=frame,
                    layer_id=layer.id,
                    state=state,
                    image=None,
                    frame_type="active",
                )

    # [Public] Convert animator to summary dict
    @staticmethod
    def animator_to_summary(animator: AnimatorEntity) -> dict:
        return {
            "id": str(animator.animator_id),
            "frame": animator.current_frame,
            "total": animator.total_frames,
            "playing": animator.is_playing,
            "speed": animator.playback_speed,
            "layer_count": len(animator.layer_states),
        }

    # [Public] Get layer state
    @staticmethod
    def get_layer_state(animator: AnimatorEntity, layer_id: str) -> Optional[dict]:
        state = animator.get_layer_state(layer_id)
        if state is None:
            return None
        return dict(getattr(state, "__dict__", {}))

    # [Public] Count active layers
    @staticmethod
    def count_active_layers(animator: AnimatorEntity) -> int:
        return len(animator.layer_states)

    # [Public] Create animator
    @staticmethod
    def create_animator(
        width: int = 1080,
        height: int = 1920,
        config: AnimatorConfig | None = None,
        compositor_port: CompositorPort | None = None,
        renderer_port: RendererPort | None = None,
        time_port: TimePort | None = None,
    ) -> AnimationController:
        _ = (
            config,
            compositor_port,
            renderer_port,
            time_port,
        )
        return AnimatorEntity(
            world_id=WorldId("runtime-world"),
            viewport=ViewportDimension(width=width, height=height, depth=0, unit="px"),
        )

    # [Helper] Classify what kind of animation action a layer needs
    @staticmethod
    def _classify_action_category(
        layer: LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> ActionCategory:
        hint = getattr(layer, "action_hint", None)
        if hint is not None:
            hint_value = getattr(hint, "value", "")
            if hint_value == "[B]":
                return ActionCategory.REVEAL
            elif hint_value == "[D]":
                return ActionCategory.MOTION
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

    @staticmethod
    def _determine_tool_type(
        layer: LayerEntity,
        category: ActionCategory,
    ) -> ToolType:
        if category == ActionCategory.REVEAL:
            return ToolType.BRUSH
        elif category == ActionCategory.EFFECT:
            return ToolType.ERASER
        else:
            return ToolType.MOVE

    @staticmethod
    def _build_brush_cursor_data(
        layer: LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> BrushCursorData:
        layer_bounds = getattr(layer, "bounds", None)
        layer_width = getattr(layer_bounds, "width", 100) if layer_bounds else 100
        layer_height = getattr(layer_bounds, "height", 100) if layer_bounds else 100
        area_ratio = (layer_width * layer_height) / max(canvas_width * canvas_height, 1)
        pressure_value = min(0.3 + area_ratio * 0.7, 1.0)
        pressure = Pressure(value=pressure_value)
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

    @staticmethod
    def _get_blend_mode(layer: LayerEntity) -> BlendMode:
        blend = getattr(layer, "blend_mode", None)
        if blend is not None and isinstance(blend, BlendMode):
            return blend
        return BlendMode.NORMAL

    @staticmethod
    def _determine_path_direction(
        layer: LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> PathDirection:
        center = getattr(layer, "center", None)
        if center is None:
            return PathDirection.FORWARD
        cx = getattr(center, "x", canvas_width / 2)
        if cx > canvas_width / 2:
            return PathDirection.REVERSE
        return PathDirection.FORWARD

    @staticmethod
    def _list_applicable_concerns(
        layer: LayerEntity,
        category: ActionCategory,
    ) -> List[str]:
        concerns = ["TransformConcern", "StateConcern"]
        if category == ActionCategory.MOTION:
            concerns.extend(["AnimationConcern", "TransitionConcern", "NavigationConcern"])
        elif category == ActionCategory.REVEAL:
            concerns.extend(["EasingConcern", "CacheConcern"])
        elif category == ActionCategory.EFFECT:
            concerns.extend(["PlaybackConcern", "SerializeConcern"])
        return concerns

    @staticmethod
    def _detect_circular_dependency(
        state: TemporalEnforcerState, new_event: TemporalEvent
    ) -> bool:
        if not new_event.cause_event_id:
            return False
        for existing_event in state.event_log:
            if existing_event.cause_event_id == str(id(new_event)) or (
                new_event.effect_ids
                and str(id(existing_event)) in new_event.effect_ids
                and existing_event.cause_event_id == str(id(new_event))
            ):
                return True
        return False

    @staticmethod
    def _log_violation(
        state: TemporalEnforcerState, violation_type: TemporalViolationType, message: str
    ):
        violation = {
            "type": violation_type.value,
            "message": message,
            "frame": state.current_frame,
            "timestamp": time.time(),
        }
        state.causality_violations.append(violation)


calculate_timeline = TimelineProcessor.calculate_timeline
prepare_timeline_actions = TimelineProcessor.prepare_timeline_actions
calculate_layer_timings = TimelineProcessor.calculate_layer_timings
compute_total_duration = TimelineProcessor.compute_total_duration
compute_complexity_score = TimelineProcessor.compute_complexity_score
determine_action_category = TimelineProcessor.determine_action_category
create_temporal_enforcer_state = TimelineProcessor.create_temporal_enforcer_state
record_event = TimelineProcessor.record_event
get_frame_dependencies = TimelineProcessor.get_frame_dependencies
describe_module = TimelineProcessor.describe_module
initialize_layer_state = TimelineProcessor.initialize_layer_state
iterate_layer_states = TimelineProcessor.iterate_layer_states
animator_to_summary = TimelineProcessor.animator_to_summary
get_layer_state = TimelineProcessor.get_layer_state
count_active_layers = TimelineProcessor.count_active_layers
create_animator = TimelineProcessor.create_animator
