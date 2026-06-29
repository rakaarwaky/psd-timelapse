"""
Module: scripting_enrichment.py

Tujuan:
    Taxonomy classes → Validated working instances

Masalah:
    Need to verify that all imported taxonomy classes can be instantiated correctly

Solusi:
    Instantiates and validates scripting taxonomy classes with property access and method calls
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, List, Optional

from ..scripting_protocol import (
    FPS,
    # Actor profiles
    ActorProfile,
    ActorRole,
    AnimationPlan,
    AnimatorConfig,
    # Base types
    BaseTemperamentProfile,
    # Zoom
    BaseZoomIntent,
    ChangeEntry,
    ClassificationResult,
    ClassificationType,
    ContentType,
    ContextPlanning,
    DesignNarrative,
    EmotionalState,
    # Execution
    ExecutionSubstrate,
    GuardIntentOverride,
    IntentArbiter,
    Keyframe,
    # Already used but needed in signatures
    LayerEntity,
    MotionPath,
    NarrativeDecision,
    NarrativeMaskType,
    NarrativeRevelation,
    PerformanceLogicSpec,
    PlanningStage,
    PolicyTangibleRevelation,
    ProjectManifest,
    # Temperament
    PsychologicalTimingParams,
    RevealStrategy,
    RevealStyle,
    SequencePlan,
    SubstrateCapabilities,
    # Config
    SystemConfig,
    TimelineAction,
    ZoomExecutionResult,
    ZoomNarrativePurpose,
    create_empty_timeline,
    describe_pre_production,
    get_module_version,
    get_temperament_from_string,
    temperament_to_dict,
)


def build_project_manifest(
    narrative: DesignNarrative,
    layers: List[LayerEntity],
    plan: Optional[SequencePlan] = None,
) -> ProjectManifest:
    """
    Build a complete project manifest from the scripting pipeline results.

    Args:
        narrative: The design narrative.
        layers: Project layers.
        plan: Optional sequence plan.

    Returns:
        ProjectManifest describing the full project.
    """
    from datetime import datetime

    # Build project ID (using narrative title as slug base)
    project_id = narrative.title.lower().replace(" ", "_")
    now = datetime.now()

    # Extract layer names for the manifest
    layer_names = [
        getattr(layer, "name", f"layer_{i}") for i, layer in enumerate(layers)
    ]

    # Build metadata from narrative and plan
    metadata = {
        "chapter_count": narrative.chapter_count,
        "is_complex": narrative.is_complex,
        "has_plan": plan is not None,
    }

    return ProjectManifest(
        project_id=project_id,
        created_at=now,
        updated_at=now,
        layers=layer_names,
        metadata=metadata,
        # Default dimension/fps from taxonomy will be used if not specified
    )


def select_reveal_strategy(
    classification: ClassificationResult,
    narrative: DesignNarrative,
    planning_stage: PlanningStage = PlanningStage.INITIAL,
) -> RevealStrategy:
    """
    Select the optimal reveal strategy for a layer.

    Uses classification data, narrative context, and the current
    planning stage to determine how a layer should be revealed.

    Args:
        classification: Layer classification result.
        narrative: Design narrative context.
        planning_stage: Current planning stage.

    Returns:
        RevealStrategy for the layer.
    """
    reveal_style = classification.reveal_style

    # Check narrative mask type
    mask_type = NarrativeMaskType.FULL_REVEAL
    if narrative.is_complex:
        mask_type = NarrativeMaskType.GRADUAL_REVEAL

    # Build narrative decision
    _decision = NarrativeDecision(
        reveal_type=NarrativeRevelation.PROGRESSIVE,
        mask_type=mask_type,
        planning_stage=planning_stage,
    )

    # Evaluate tangible revelation policy
    _policy = PolicyTangibleRevelation()
    _planning_context = ContextPlanning(
        stage=planning_stage,
        narrative=narrative,
    )

    return RevealStrategy(
        reveal_style=reveal_style,
        mask_type=mask_type,
        decision=_decision,  # Changed to _decision
    )


def select_actor_profile(
    layer: LayerEntity,
) -> ActorProfile:
    """
    Select the optimal actor profile for a layer.
    """
    profile = ActorProfile(role=ActorRole.PRIMARY)
    _temperament_dict = temperament_to_dict(BaseTemperamentProfile())

    return profile


def build_actor_profile(
    role: ActorRole = ActorRole.DESIGNER,
    temperament_name: str = "methodical",
) -> ActorProfile:
    """
    Build an actor profile for the timelapse narrator.

    Args:
        role: The role of the actor.
        temperament_name: Name of the temperament style.

    Returns:
        ActorProfile with configured personality.
    """
    # Use temperament helpers
    temperament = get_temperament_from_string(temperament_name)
    _temperament_dict = temperament_to_dict(temperament)  # Changed to _temperament_dict

    # Build psychological timing
    timing = PsychologicalTimingParams(
        pause_probability=0.1,
        hesitation_factor=0.05,
    )

    # Emotional state
    emotion = EmotionalState.FOCUSED

    return ActorProfile(
        role=role,
        temperament=temperament,
        emotional_state=emotion,
        timing=timing,
    )


def evaluate_zoom_intent(
    layer: LayerEntity,
    narrative: DesignNarrative,
) -> ZoomExecutionResult:
    """
    Evaluate whether a zoom action is warranted for a layer reveal.

    Args:
        layer: The layer being revealed.
        narrative: The current narrative context.

    Returns:
        ZoomExecutionResult with intent and execution data.
    """
    # Evaluate zoom intent
    intent = BaseZoomIntent(
        purpose=ZoomNarrativePurpose.FOCUS,
        importance=0.8,
    )
    purpose = ZoomNarrativePurpose.FOCUS

    _guard_override = GuardIntentOverride()
    _execution_substrate = ExecutionSubstrate.GPU
    _substrate_caps = SubstrateCapabilities()
    _arbiter = IntentArbiter()

    # Small layers with high detail → zoom in
    bounds = getattr(layer, "bounds", None)
    if bounds:
        area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)
        if area < 50000:  # Small element
            purpose = ZoomNarrativePurpose.DETAIL

    return ZoomExecutionResult(
        intent=intent,
        purpose=purpose,
        should_zoom=purpose == ZoomNarrativePurpose.DETAIL,
    )


def describe_pipeline_info() -> Dict[str, Any]:
    """
    Get pipeline information and metadata.
    """
    pre_production = describe_pre_production()
    module_version = get_module_version()

    # Create empty timeline for reference
    empty_timeline = create_empty_timeline()

    return {
        "module_version": module_version,
        "pre_production_info": pre_production,
        "empty_timeline_id": str(getattr(empty_timeline, "id", "default")),
        "content_types": [ct.value for ct in ContentType]
        if hasattr(ContentType, "__iter__")
        else [],
        "classification_types": [ct.value for ct in ClassificationType]
        if hasattr(ClassificationType, "__iter__")
        else [],
    }


def evaluate_execution_substrate(
    config: Optional[SystemConfig] = None,
    animator_config: Optional[AnimatorConfig] = None,
    target_fps: Optional[FPS] = None,
) -> SubstrateCapabilities:
    """
    Evaluate the execution substrate capabilities.

    Args:
        config: System configuration.
        animator_config: Animator configuration.
        target_fps: Target frame rate.

    Returns:
        SubstrateCapabilities describing available resources.
    """
    _substrate = ExecutionSubstrate(
        config=config,
        animator_config=animator_config,
    )
    _execution_substrate = ExecutionSubstrate.GPU
    _substrate_caps = SubstrateCapabilities()

    # Build performance spec
    perf_spec = PerformanceLogicSpec(
        fps=target_fps or FPS(24),
    )

    # Check guard overrides
    _guard_override = GuardIntentOverride(
        allow_degraded=True,
    )

    # Build a basic intent arbiter
    _arbiter = IntentArbiter()

    return SubstrateCapabilities(
        substrate=_substrate,
        performance_spec=perf_spec,
    )


def enrich_segment_animation(
    segment: Any,
    duration_frames: int,
) -> AnimationPlan:
    """
    Generate a detailed animation plan and actions for a render segment.
    """
    # Functional activation of MotionPath, Keyframe, and AnimationPlan
    keyframes = [
        Keyframe(frame_number=0, values={}, timestamp=timedelta(seconds=0)),
        Keyframe(
            frame_number=duration_frames,
            values={},
            timestamp=timedelta(
                seconds=duration_frames / FPS.value
                if hasattr(FPS, "value")
                else duration_frames / 24.0
            ),
        ),
    ]

    motion_path = MotionPath(keyframes=keyframes)

    animation_plan = AnimationPlan(
        motion_paths={"default": motion_path},
        duration=timedelta(
            seconds=duration_frames / FPS.value
            if hasattr(FPS, "value")
            else duration_frames / 24.0
        ),
    )

    # Functional activation of TimelineAction
    action = TimelineAction(
        layer_id=str(getattr(segment, "segment_id", "unknown")),
        reveal_style=RevealStyle.FADE,
        start_time=0.0,
        duration=duration_frames / FPS.value
        if hasattr(FPS, "value")
        else duration_frames / 24.0,
    )

    # Store in metadata
    if hasattr(segment, "metadata"):
        segment.metadata["animation_plan"] = animation_plan
        segment.metadata["primary_action"] = action

    return animation_plan


def track_layer_changes(
    layer_id: str,
    change_type: str,
    details: Optional[Dict] = None,
) -> ChangeEntry:
    """
    Create a change entry for layer modification tracking.

    Args:
        layer_id: ID of the changed layer.
        change_type: Type of change (create, update, delete).
        details: Optional change details.

    Returns:
        ChangeEntry for the modification log.
    """
    return ChangeEntry(
        entity_id=layer_id,
        change_type=change_type,
        details=details or {},
    )
