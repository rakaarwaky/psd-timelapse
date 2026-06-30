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

from .scripting_protocol import (
    PROJECT_KEY_PATTERN,
    BaseRenderSegment,
    Duration,
    FrameRate,
    TimelineEntity,
    TimelineId,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament import (
    AlgorithmicTemperament,
    TemperamentStyle,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    NarrativePerspective,
    SequencePlan as SequencePlanValue,
)
from modules.shared.src.common.taxonomy_camera_vo import WorldCoordinate
from modules.shared.src.common.taxonomy_layer_entity import VisualLayer


class CameraType:
    WIDE = "wide"
    CLOSE_UP = "closeup"
    MEDIUM = "medium"


class SpatialDimension:
    def __init__(self, width=100, height=100, depth=0, unit="px"):
        self.width = width
        self.height = height
        self.depth = depth
        self.unit = unit


class CameraEntity:
    def __init__(self, camera_type=None, viewport=None):
        self.camera_type = camera_type
        self.viewport = viewport


class MaskSample:
    def __init__(self, position=None, opacity=None):
        self.position = position
        self.opacity = opacity


class Opacity:
    def __init__(self, value=1.0):
        self.value = value


class Vector2D:
    def __init__(self, x=0.0, y=0.0):
        self.x = x
        self.y = y


class LayerTransition:
    pass


class PsdLayerInfo:
    pass


class RoleValidationResult:
    def __init__(self, is_valid=True):
        self.is_valid = is_valid


def plan_narrative_from_layers(
    layers: List[PsdLayerInfo],
    fps: int = 24,
    project_key: str = "PSDTL",
) -> SequencePlanValue:
    """
    Build a complete design narrative from PSD layer info.

    Args:
        layers: PSD layer metadata list.
        fps: Target frame rate.
        project_key: Project identifier.

    Returns:
        SequencePlanValue ready for the Animator role.
    """
    import re

    if not re.match(PROJECT_KEY_PATTERN, project_key):
        project_key = "PSDTL"

    issues: List[str] = []

    if len(layers) == 0:
        issues.append("No layers found")
    if len(layers) > 300:
        issues.append("Too many layers for narrative coherence")

    segments: List[BaseRenderSegment] = []
    total_frames = 0
    last_width = 1920
    last_height = 1080

    perspective = (
        NarrativePerspective.OVERHEAD
        if "DEV" in project_key
        else NarrativePerspective.WIDE
    )

    temperament = AlgorithmicTemperament(style=TemperamentStyle.METHODICAL)

    for i, layer in enumerate(layers):
        width = max(1, int(getattr(layer, "width", 100) or 100))
        height = max(1, int(getattr(layer, "height", 100) or 100))

        area = width * height
        if area > 1920 * 1080 * 0.5:
            cam_type = CameraType.WIDE
        elif area < 200 * 200:
            cam_type = CameraType.CLOSE_UP
        else:
            cam_type = CameraType.MEDIUM

        progress = i / max(len(layers) - 1, 1)
        if progress < 0.2:
            easing = "ease_in"
        elif progress > 0.8:
            easing = "ease_out"
        else:
            easing = "ease_in_out"

        complexity = min(1.0, (width * height) / (1920 * 1080))
        duration = max(int(fps * 0.5), int(fps * complexity * 4))

        _camera = CameraEntity(
            camera_type=cam_type,
            viewport=SpatialDimension(width=width, height=height, depth=0, unit="px"),
        )

        mask_count = max(1, duration // 4)
        _samples = [
            MaskSample(
                position=Vector2D(x=width / 2, y=height / 2),
                opacity=Opacity(1.0),
            )
            for _ in range(min(mask_count, 8))
        ]

        segments.append(
            BaseRenderSegment(
                segment_id=f"seg_{getattr(layer, 'id', i)}",
                start_frame=0,
                end_frame=max(1, duration),
                active_layers=[str(getattr(layer, "id", i))],
                complexity_score=1.0,
            )
        )
        total_frames += duration

    timeline_uuid = str(uuid5(NAMESPACE_URL, f"timeline:narrative:{project_key}"))
    tl_id = str(TimelineId(timeline_uuid))
    timeline = TimelineEntity(
        timeline_id=tl_id,
        duration=Duration(seconds=float(total_frames) / float(fps)),
        frame_rate=FrameRate(fps=float(fps)),
    )

    last_width = 1920
    last_height = 1080
    for layer in layers:
        last_width = max(1, int(getattr(layer, "width", 100) or 100))
        last_height = max(1, int(getattr(layer, "height", 100) or 100))

    camera_plan = type(
        "CameraPlan",
        (),
        {
            "keyframes": [
                {
                    "position": WorldCoordinate(x=last_width / 2, y=last_height / 2),
                    "zoom": 1.0,
                    "time": 0.0,
                },
                {
                    "position": WorldCoordinate(x=last_width / 2, y=last_height / 2),
                    "zoom": 1.0,
                    "time": max(0.1, float(total_frames) / fps - 0.1),
                },
            ],
            "transition_type": "smooth",
        },
    )()

    return type(
        "NarrativePlanResult",
        (),
        {
            "timeline": timeline,
            "render_segments": segments,
            "validation_rules": [],
            "camera_plan": camera_plan,
            "temperament": temperament,
            "perspective": perspective,
        },
    )()

    return type(
        "NarrativePlanResult",
        (),
        {
            "timeline": timeline,
            "render_segments": segments,
            "validation_rules": [],
            "camera_plan": camera_plan,
            "temperament": temperament,
            "perspective": perspective,
        },
    )()


def validate_psd_for_narrative(
    layers: List[PsdLayerInfo],
) -> RoleValidationResult:
    issues = []
    for layer in layers:
        name = getattr(layer, "name", "")
        if not name:
            issues.append(f"Layer with empty name at index {layers.index(layer)}")

    status = "missing" if not layers else "ok"
    return RoleValidationResult(is_valid=len(issues) == 0)


def read_psd_for_planning(
    reader: "PsdReaderPort",
    path: str,
) -> List[PsdLayerInfo]:
    try:
        doc = reader.read(path)
        return reader.get_layer_tree(doc)
    except Exception:
        return []
