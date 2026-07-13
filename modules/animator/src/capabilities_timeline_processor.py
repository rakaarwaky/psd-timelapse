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
from modules.shared.src.animator.contract_animator_state_protocol import (
    AnimatorProtocol,
)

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
    CacheConcern,
    LayerAnimState,
    LayerEntity,
    LayerRenderConfig,
    LayerTiming,
    PolicyDiscreteActionSequencing,
    Pressure,
    RenderFrame,
    SmartAction,
    StateConcern,
    TemporalEnforcerState,
    TemporalEvent,
    TemporalViolationType,
    TimelineAggregate,
    TimelineEntity,
    TransitionConcern,
    ViewportDimension,
    VisibilityState,
    WorldId,
)

# ============================================================
# SECTION: capabilities_timeline_calculator
# ============================================================

class TimelineCalculator(TimelineProcessorProtocol):
    # [Public] Transform an AnimationPlan (intents) into a TimelineAggregate (scheduled actions)
    @staticmethod
    def calculate_timeline(
        plan: AnimationPlan, world_id: WorldId, validate_causality: bool = True
    ) -> TimelineAggregate:
        """
        Transform an AnimationPlan (intents) into a TimelineAggregate (scheduled actions).
        """
        timeline = TimelineAggregate(world_id=world_id)
        # Map animation plan duration and frame rate
        timeline.duration = plan.duration
        timeline.frame_rate = FrameRate(fps=float(plan.frame_rate))
        # Process motion paths into timeline actions
        for layer_id, path in plan.motion_paths.items():
            # Map path points to timeline actions if necessary
            # For simplicity, we create a basic reveal action for each path
            action = TimelineAction(
                layer_id=layer_id,
                reveal_style=RevealStyle.BRUSH,  # Default or derive from path metadata
                start_time=0.0,  # Derivation logic here
                duration=path.duration.total_seconds(),
                target_position=path.keyframes[-1].values.get("position")
                if getattr(path, "keyframes", None)
                else None,
            )
            timeline.actions.append(action)
        # Finalize timeline with narrative mapping
        _legacy_timeline = Timeline()
        _smart = SmartAction(
            layer_id="dummy", reveal_style=RevealStyle.DRAG, start_time=0.0, duration=0.0
        )
        return timeline

# ============================================================
# SECTION: capabilities_timeline_action_preparer
# ============================================================

class TimelineActionPreparer:
    # [Public] Analyze layers and prepare animation action descriptors
    @staticmethod
    def prepare_timeline_actions(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        action_sequencing: PolicyDiscreteActionSequencing = None,
    ) -> List[dict[str, object]]:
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
        for idx, layer in enumerate(layers):
            # Skip invisible layers
            if not layer.visible:
                continue
            # Determine action category from layer properties
            category = TimelineActionPreparer._classify_action_category(layer, canvas_width, canvas_height)
            # Determine tool type
            tool = TimelineActionPreparer._determine_tool_type(layer, category)
            # Build brush cursor data for brush-based animations
            cursor_data = None
            if tool == ToolType.BRUSH:
                cursor_data = TimelineActionPreparer._build_brush_cursor_data(layer, canvas_width, canvas_height)
            # Determine blend mode influence
            blend = TimelineActionPreparer._get_blend_mode(layer)
            # Build visibility transition
            visibility = VisibilityState.HIDDEN if idx > 0 else VisibilityState.VISIBLE
            # Determine path direction based on layer position
            path_dir = TimelineActionPreparer._determine_path_direction(layer, canvas_width, canvas_height)
            action_desc = {
                "layer_id": str(layer.id) if hasattr(layer, "id") else str(idx),
                "category": category,
                "tool": tool,
                "brush_cursor": cursor_data,
                "blend_mode": blend,
                "initial_visibility": visibility,
                "path_direction": path_dir,
                "concerns": TimelineActionPreparer._list_applicable_concerns(layer, category),
            }
            actions.append(action_desc)
        return actions

    # [Helper] Classify what kind of animation action a layer needs
    @staticmethod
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
        # Background layers (bottom, large coverage) -> EFFECT (just appear)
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
        """
        Determine which tool type to simulate for this layer's animation.
        """
        if category == ActionCategory.REVEAL:
            return ToolType.BRUSH
        elif category == ActionCategory.EFFECT:
            return ToolType.ERASER  # Just appearing, no real tool
        else:
            return ToolType.MOVE

    @staticmethod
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
        # Normalize pressure: larger layers -> higher pressure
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

    @staticmethod
    def _get_blend_mode(layer: LayerEntity) -> BlendMode:
        """
        Extract the blend mode from a layer, defaulting to NORMAL.
        """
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
        """
        Determine animation path direction based on layer position.
        """
        center = getattr(layer, "center", None)
        if center is None:
            return PathDirection.FORWARD
        cx = getattr(center, "x", canvas_width / 2)
        # If layer is in the right half, animate from right (reverse)
        if cx > canvas_width / 2:
            return PathDirection.REVERSE
        return PathDirection.FORWARD

    @staticmethod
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

# ============================================================
# SECTION: capabilities_timing_calculator
# ============================================================

class TimingCalculator:
    # [Public] Compute a 0.0-1.0 complexity score for a layer
    @staticmethod
    def compute_complexity_score(
        layer: LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> float:
        """
        Compute a 0.0-1.0 complexity score for a layer.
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
        # Factor 1: Coverage (0-1, capped at 1)
        coverage = min(layer_area / canvas_area, 1.0)
        # Factor 2: Aspect ratio deviation from 1:1 (elongated = more complex)
        aspect = max(w, h) / min(w, h)
        aspect_factor = min((aspect - 1.0) / 4.0, 1.0)  # Normalize: 5:1 -> 1.0
        # Factor 3: Distance from canvas center (normalized)
        cx = x + w / 2
        cy = y + h / 2
        dx = abs(cx - canvas_width / 2) / max(canvas_width / 2, 1)
        dy = abs(cy - canvas_height / 2) / max(canvas_height / 2, 1)
        center_offset = math.sqrt(dx * dx + dy * dy) / math.sqrt(2)
        # Weighted combination
        score = (coverage * 0.5) + (aspect_factor * 0.2) + (center_offset * 0.3)
        return max(0.05, min(score, 1.0))

    @staticmethod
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

    @staticmethod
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
            complexity = TimingCalculator.compute_complexity_score(layer, canvas_width, canvas_height)
            category = TimingCalculator.determine_action_category(layer, complexity)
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

    @staticmethod
    def compute_total_duration(
        timings: List[LayerTiming],
        fps: int = 24,
    ) -> Duration:
        """
        Compute total video duration in seconds from layer timings.
        """
        total_frames = sum(t.total_frames for t in timings)
        return Duration(seconds=total_frames / max(fps, 1))

# ============================================================
# SECTION: capabilities_temporal_enforcer
# ============================================================

class TemporalEnforcer:
    # [Public] Create temporal enforcer state
    @staticmethod
    def create_temporal_enforcer_state() -> TemporalEnforcerState:
        """Create a new state for temporal causality enforcement"""
        return TemporalEnforcerState(
            event_log=[],
            current_frame=0,
            causality_violations=[],
        )

    @staticmethod
    def record_event(state: TemporalEnforcerState, event: TemporalEvent) -> bool:
        """
        Record an event if it doesn't violate causality
        Args:
            state: The current temporal enforcer state
            event: TemporalEvent to record
        Returns:
            bool: True if event was recorded, False if violated causality
        """
        # Check frame dependency
        if event.frame_number != state.current_frame + 1:
            TemporalEnforcer._log_violation(
                state,
                TemporalViolationType.FRAME_SKIP,
                f"Frame {event.frame_number} not sequential after {state.current_frame}",
            )
            return False
        # Check cause exists if specified
        if event.cause_event_id:
            cause_exists = False
            for e in state.event_log:
                if e.effect_ids and event.cause_event_id in e.effect_ids:
                    cause_exists = True
                    break
            if not cause_exists:
                TemporalEnforcer._log_violation(
                    state,
                    TemporalViolationType.EFFECT_BEFORE_CAUSE,
                    f"Effect references non-existent cause: {event.cause_event_id}",
                )
                return False
        # Check for circular dependencies
        if TemporalEnforcer._detect_circular_dependency(state, event):
            TemporalEnforcer._log_violation(
                state,
                TemporalViolationType.CIRCULAR_DEPENDENCY,
                f"Circular dependency detected with event: {event.event_type}",
            )
            return False
        # Event is valid
        state.event_log.append(event)
        state.current_frame = event.frame_number
        return True

    @staticmethod
    def get_frame_dependencies(
        state: TemporalEnforcerState, frame_num: int
    ) -> List[TemporalEvent]:
        """Get all events that frame depends on"""
        if frame_num <= 0:
            return []
        dependencies = []
        for event in state.event_log:
            if event.frame_number < frame_num and event.effect_ids:
                # This event might have effects in future frames
                dependencies.append(event)
        return dependencies

    @staticmethod
    def _detect_circular_dependency(
        state: TemporalEnforcerState, new_event: TemporalEvent
    ) -> bool:
        """Detect if adding this event creates a circular dependency"""
        # Simplified check - in practice would need full graph traversal
        if not new_event.cause_event_id:
            return False
        # Check if this event's cause somehow depends on this event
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
        """Log a causality violation"""
        violation = {
            "type": violation_type.value,
            "message": message,
            "frame": state.current_frame,
            "timestamp": time.time(),
        }
        state.causality_violations.append(violation)

# ============================================================
# SECTION: capabilities_temporal_info_operations
# ============================================================

class TemporalInfoOperations:
    # [Utility] Describe module
    @staticmethod
    def describe_module() -> str:
        """Return a description of temporal engine capabilities for compatibility flows."""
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

# ============================================================
# SECTION: capabilities_layer_state_initializer
# ============================================================

class LayerStateInitializer:
    # [Public] Initialize layer state
    @staticmethod
    def initialize_layer_state(layer: object) -> LayerAnimState:
        """
        Create initial animation state for a layer.
        Args:
            layer: LayerEntity object OR layer ID string
        Returns:
            Initialized LayerAnimState
        """
        if isinstance(layer, str):
            # String ID mode: initialize with default values
            return LayerAnimState(position=Vector2(0, 0), opacity=1.0, visible=True)
        # LayerEntity mode: use actual layer properties
        opacity_val = (
            layer.opacity.value if hasattr(layer.opacity, "value") else float(layer.opacity)
        )
        return LayerAnimState(
            position=layer.position,
            opacity=opacity_val,
            visible=layer.visible,
            bounds=layer.bounds,
        )

# ============================================================
# SECTION: capabilities_layer_state_iterator
# ============================================================

class LayerStateIterator:
    # [Public] Iterate layer states
    @staticmethod
    def iterate_layer_states(
        layer: LayerEntity,
        timeline_info: dict[str, object],
        controller: AnimatorProtocol,
    ) -> Iterator[RenderFrame]:
        """
        Yields RenderFrame for each frame - pure generator, NO I/O.
        Args:
            layer: Layer entity to animate
            timeline_info: dict with start_frame, end_frame, total_frames, action
            controller: Animation controller (injected, follows Orchestration Pattern)
        Yields:
            RenderFrame for each frame in the timeline with state but NO image.
        """
        start_frame = timeline_info.get("start_frame", 0)
        end_frame = timeline_info.get("end_frame", 100)
        total_frames = timeline_info.get("total_frames", 100)
        action = timeline_info.get("action")
        duration_frames = end_frame - start_frame
        # Controller is already initialized by caller (orchestrator)
        # Track last active frame for hold detection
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
            # Calculate animation progress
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

# ============================================================
# SECTION: capabilities_animator_entity_driver
# ============================================================

class AnimatorEntityDriver:
    # [Public] Convert animator to summary dict
    @staticmethod
    def animator_to_summary(animator: AnimatorEntity) -> dict:
        """Konversi AnimatorEntity ke summary dict."""
        return {
            "id": str(animator.animator_id),
            "frame": animator.current_frame,
            "total": animator.total_frames,
            "playing": animator.is_playing,
            "speed": animator.playback_speed,
            "layer_count": len(animator.layer_states),
        }

    @staticmethod
    def get_layer_state(animator: AnimatorEntity, layer_id: str) -> Optional[dict]:
        """Ambil state animasi untuk layer tertentu."""
        state = animator.get_layer_state(layer_id)
        if state is None:
            return None
        return dict(getattr(state, "__dict__", {}))

    @staticmethod
    def count_active_layers(animator: AnimatorEntity) -> int:
        """Hitung jumlah layer dengan state aktif."""
        _cache = CacheConcern()
        _state = StateConcern()
        _transition = TransitionConcern()
        _timeline = TimelineEntity()
        _config = LayerRenderConfig()
        return len(animator.layer_states)

# ============================================================
# SECTION: capabilities_animator_factory
# ============================================================

class AnimatorFactory:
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
        """
        Factory: Create AnimationController (alias for Orchestrator) with wired strategies.
        """
        # Classless capability rule:
        # return canonical taxonomy entity for runtime animation state.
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


calculate_timeline = TimelineCalculator.calculate_timeline
prepare_timeline_actions = TimelineActionPreparer.prepare_timeline_actions
compute_complexity_score = TimingCalculator.compute_complexity_score
determine_action_category = TimingCalculator.determine_action_category
calculate_layer_timings = TimingCalculator.calculate_layer_timings
compute_total_duration = TimingCalculator.compute_total_duration
create_temporal_enforcer_state = TemporalEnforcer.create_temporal_enforcer_state
record_event = TemporalEnforcer.record_event
get_frame_dependencies = TemporalEnforcer.get_frame_dependencies
count_active_layers = AnimatorEntityDriver.count_active_layers
create_animator = AnimatorFactory.create_animator

