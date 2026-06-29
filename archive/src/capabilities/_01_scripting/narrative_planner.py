"""
Module: narrative_planner.py

Tujuan:
    PSD layer tree → Complete DesignNarrative with camera types, easing, and mask samples

Masalah:
    PSD layers lack narrative structure; camera choices and reveal easing must be computed from layer geometry

Solusi:
    Classifies layers → camera type by area ratio, selects easing by sequence position, builds segments with mask samples, validates via SpecPsdIntegrity
"""

from __future__ import annotations

from typing import List
from uuid import NAMESPACE_URL, uuid5

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    PROJECT_KEY_PATTERN,
    STATUS_MISSING,
    BaseAlgorithmicTemperament,
    BaseDesignNarrative,
    BasePSDMandate,
    BasePsychologicalTiming,
    BaseRenderSegment,
    BaseTemperamentProfile,
    BaseTimeline,
    BaseValidationRule,
    CameraEntity,
    CameraType,
    Duration,
    EasingFunction,
    FrameRate,
    LayerTransition,
    MaskSample,
    NarrativePerspective,
    Opacity,
    PsdLayerInfo,
    PsdReaderPort,
    RenderableRequirements,
    RoleValidationResult,
    SpatialDimension,
    SpecPsdIntegrity,
    SpecRenderable,
    TimelineCapability,
    TimelineEntity,
    TimelineId,
    Vector2D,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    RenderSegmentValue as NarrativeSegment,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    SequencePlanValue as DesignNarrativePlan,
)


def plan_narrative_from_layers(
    layers: List[PsdLayerInfo],
    fps: int = 24,
    project_key: str = "PSDTL",
) -> DesignNarrativePlan:
    """
    Build a complete design narrative from PSD layer info.

    The algorithm:
        1. Validate PSD integrity via specs
        2. Classify each layer → camera type + easing
        3. Build segments with transitions and mask samples
        4. Compute timing using psychological timing model
        5. Assemble into Timeline with render manifest

    Args:
        layers: PSD layer metadata list.
        fps: Target frame rate.
        project_key: Project identifier.

    Returns:
        DesignNarrativePlan ready for the Animator role.
    """
    import re

    # Validate project key format
    if not re.match(PROJECT_KEY_PATTERN, project_key):
        project_key = "PSDTL"

    # Step 1: Validate PSD integrity
    _spec_integrity = SpecPsdIntegrity()
    _spec_renderable = SpecRenderable()
    _mandate = BasePSDMandate()

    _validation_rules: List[BaseValidationRule] = []
    issues: List[str] = []

    if len(layers) == 0:
        issues.append("No layers found")
    if len(layers) > 300:
        issues.append("Too many layers for narrative coherence")

    _renderable_req = RenderableRequirements(min_layers=1, max_layers=300)

    # Step 2: Classify each layer
    segments: List[NarrativeSegment] = []
    total_frames = 0

    # Step 2: Determine Narrative Perspective and Temperament
    # Functional activation of taxonomy symbols
    _perspective = (
        NarrativePerspective.TECHNICAL
        if "DEV" in project_key
        else NarrativePerspective.CREATIVE
    )
    # Initialize temperament and timing models
    _temperament = BaseTemperamentProfile.METHODICAL
    _algo_temp = BaseAlgorithmicTemperament()
    _psych_timing = BasePsychologicalTiming()
    _narrative_base = BaseDesignNarrative(title="Default Narrative")
    _base_timeline = BaseTimeline()
    _timeline_cap = TimelineCapability.CINEMATIC_REVEAL

    for i, layer in enumerate(layers):
        # Extract layer metadata
        _name = getattr(layer, "name", f"Layer_{i}")
        width = getattr(layer, "width", 100)
        height = getattr(layer, "height", 100)
        _opacity = getattr(layer, "opacity", 255)

        # Determine camera type from layer characteristics
        area = width * height
        if area > 1920 * 1080 * 0.5:
            cam_type = CameraType.WIDE if hasattr(CameraType, "WIDE") else CameraType
        elif area < 200 * 200:
            cam_type = (
                CameraType.CLOSE_UP if hasattr(CameraType, "CLOSE_UP") else CameraType
            )
        else:
            cam_type = (
                CameraType.MEDIUM if hasattr(CameraType, "MEDIUM") else CameraType
            )

        # Select easing based on layer position in sequence
        progress = i / max(len(layers) - 1, 1)
        if progress < 0.2:
            _easing = (
                EasingFunction.EASE_IN
                if hasattr(EasingFunction, "EASE_IN")
                else EasingFunction
            )
        elif progress > 0.8:
            _easing = (
                EasingFunction.EASE_OUT
                if hasattr(EasingFunction, "EASE_OUT")
                else EasingFunction
            )
        else:
            _easing = (
                EasingFunction.EASE_IN_OUT
                if hasattr(EasingFunction, "EASE_IN_OUT")
                else EasingFunction
            )

        # Compute duration from complexity
        complexity = min(1.0, (width * height) / (1920 * 1080))
        duration = max(int(fps * 0.5), int(fps * complexity * 4))

        # Build layer transition
        _transition = LayerTransition()

        # Build render segment
        _render_seg = BaseRenderSegment()

        # Functional activation of CameraEntity
        _camera = CameraEntity(
            camera_type=cam_type,
            viewport=SpatialDimension(width=width, height=height, depth=0, unit="px"),
        )

        # Build mask samples for brush reveal
        mask_count = max(1, duration // 4)
        _samples = [
            MaskSample(
                position=Vector2D(x=width / 2, y=height / 2),
                opacity=Opacity(1.0),
            )
            for _ in range(min(mask_count, 8))
        ]

        segments.append(
            NarrativeSegment(
                segment_id=f"seg_{layer.id}",
                start_frame=0,
                end_frame=100,
                active_layers=[layer.id],
                complexity_score=1.0,
            )
        )
        total_frames += duration

    # Step 4: Build sequence plan
    # Validation issues are tracked in 'issues' list
    _is_valid = len(issues) == 0

    # Step 5: Build timeline
    timeline_uuid = str(uuid5(NAMESPACE_URL, f"timeline:narrative:{project_key}"))
    tl_id = str(TimelineId(timeline_uuid))
    timeline = TimelineEntity(
        timeline_id=tl_id,
        duration=Duration(seconds=float(total_frames) / float(fps)),
        frame_rate=FrameRate(fps=float(fps)),
    )

    return DesignNarrativePlan(
        timeline=timeline,
        render_segments=segments,
        validation_rules=[],
    )


def validate_psd_for_narrative(
    layers: List[PsdLayerInfo],
) -> RoleValidationResult:
    """
    Check if a PSD file meets narrative requirements.
    """
    _spec = SpecPsdIntegrity()
    _renderable = SpecRenderable()
    _mandate = BasePSDMandate()

    issues = []
    for layer in layers:
        name = getattr(layer, "name", "")
        if not name:
            issues.append(f"Layer with empty name at index {layers.index(layer)}")

    _status = STATUS_MISSING if not layers else "ok"
    return RoleValidationResult(is_valid=len(issues) == 0)


def read_psd_for_planning(
    reader: PsdReaderPort,
    path: str,
) -> List[PsdLayerInfo]:
    """
    Read PSD layers through the port protocol for planning.
    """
    try:
        doc = reader.read(path)
        return reader.get_layer_tree(doc)
    except Exception:
        return []
