"""Module: capabilities_camera_processor.py"""
import math
from typing import List

from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.common.taxonomy_base_event import TimelineId
from modules.shared.src.common.taxonomy_base_vo import (
    CameraKeyframe,
    SemanticZoomIntent,
)
from modules.shared.src.animator.contract_camera_director_protocol import (
    CameraDirectorProtocol,
)
from modules.shared.src.animator.taxonomy_animator_camera_entity import (
    CameraEntity,
    CameraSequence,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    CameraEntityBase,
    EmotionalState,
    LayerEntity,
    MotionBlurSystem,
    TimelineEntity,
    ViewportEntity,
    WorldId,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity

CameraPosition = Vector2

# ============================================================
# SECTION: capabilities_camera_director
# ============================================================

def direct_camera_for_layers(
    layers: List[LayerEntity],

    layer_durations: List[int],

    canvas_width: int,

    canvas_height: int,

    transition_frames: int = 12,

) -> CameraSequence:

    keyframes: List[CameraKeyframe] = []

    current_frame = 0

    canvas_area = canvas_width * canvas_height

    for i, layer in enumerate(layers):

        duration = layer_durations[i] if i < len(layer_durations) else 24

        bounds = getattr(layer, "bounds", None)

        if bounds:

            lx = getattr(bounds, "x", 0)

            ly = getattr(bounds, "y", 0)

            lw = max(getattr(bounds, "width", 1), 1)

            lh = max(getattr(bounds, "height", 1), 1)

        else:

            lx, ly = 0, 0

            lw, lh = canvas_width, canvas_height

        center_x = lx + lw / 2.0

        center_y = ly + lh / 2.0

        layer_area = lw * lh

        coverage = layer_area / max(canvas_area, 1)

        if coverage < 0.05:

            target_zoom = min(4.0, canvas_width / (lw * 1.3))

            hint = "zoom_in_detail"

        elif coverage < 0.2:

            target_zoom = min(2.5, canvas_width / (lw * 1.5))

            hint = "zoom_in"

        elif coverage > 0.8:

            target_zoom = 1.0

            hint = "hold_wide"

        else:

            target_zoom = max(1.0, canvas_width / (lw * 2.0))

            hint = "pan"

        keyframes.append(

            CameraKeyframe(

                frame=current_frame,

                center_x=center_x,

                center_y=center_y,

                zoom=target_zoom,

                action_hint=hint,

            )

        )

        current_frame += transition_frames

        keyframes.append(

            CameraKeyframe(

                frame=current_frame,

                center_x=center_x,

                center_y=center_y,

                zoom=target_zoom,

                action_hint="hold",

            )

        )

        current_frame += duration

        if (i + 1) % 5 == 0 and i < len(layers) - 1:

            keyframes.append(

                CameraKeyframe(

                    frame=current_frame,

                    center_x=canvas_width / 2.0,

                    center_y=canvas_height / 2.0,

                    zoom=1.0,

                    action_hint="context_zoom_out",

                )

            )

            current_frame += transition_frames

    return CameraSequence(

        keyframes=keyframes,

        total_frames=current_frame,

        canvas_width=canvas_width,

        canvas_height=canvas_height,

    )



def build_camera_entity(
    kf: CameraKeyframe,

    canvas_width: int,

    canvas_height: int,

) -> CameraEntity:

    viewport = ViewportEntity(

        width=canvas_width,

        height=canvas_height,

        zoom=kf.zoom,

    )

    base = CameraEntityBase(zoom=kf.zoom)

    world_id = WorldId("cam_world")

    world = WorldEntity(id=world_id, width=canvas_width, height=canvas_height)

    return CameraEntity(

        x=kf.center_x,

        y=kf.center_y,

        zoom=kf.zoom,

        viewport=viewport,

        world=world,

        base=base,

    )



def create_motion_blur_config(
    speed_px_per_frame: float,

    threshold: float = 5.0,

) -> MotionBlurSystem:

    intensity = min(1.0, speed_px_per_frame / 50.0)

    enabled = speed_px_per_frame > threshold

    return MotionBlurSystem(

        enabled=enabled,

        intensity=round(intensity, 2),

    )



def compute_pan_speed(
    kf_from: CameraKeyframe,

    kf_to: CameraKeyframe,

) -> float:

    dx = kf_to.center_x - kf_from.center_x

    dy = kf_to.center_y - kf_from.center_y

    distance = math.sqrt(dx * dx + dy * dy)

    frame_diff = max(kf_to.frame - kf_from.frame, 1)

    return distance / frame_diff



def plan_virtual_actor_emotion(
    layer_complexity: float,

) -> EmotionalState:

    if layer_complexity > 0.7:

        return (

            EmotionalState.FOCUSED

            if hasattr(EmotionalState, "FOCUSED")

            else EmotionalState

        )

    elif layer_complexity > 0.4:

        return (

            EmotionalState.NEUTRAL

            if hasattr(EmotionalState, "NEUTRAL")

            else EmotionalState

        )

    else:

        return (

            EmotionalState.RELAXED

            if hasattr(EmotionalState, "RELAXED")

            else EmotionalState

        )



def build_timeline_for_sequence(
    sequence: CameraSequence,

) -> TimelineEntity:

    tl_id = TimelineId(f"cam_tl_{sequence.total_frames}")

    entity = TimelineEntity(id=tl_id)

    return entity



def get_camera_module_description() -> str:
    mod_desc = ""

    temp_desc = ""

    return f"Camera Director: {mod_desc} | {temp_desc}"



def camera_to_summary(camera: CameraEntity) -> dict:
    return dict(getattr(camera, "__dict__", {}))



def get_camera_zoom(camera: CameraEntity) -> float:
    return camera.zoom_level



def is_camera_locked(camera: CameraEntity) -> bool:
    return camera.is_locked



def is_camera_animating(camera: CameraEntity) -> bool:
    return camera.is_animating



def resolve_zoom_intent(raw: str) -> SemanticZoomIntent:
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")

    try:

        return SemanticZoomIntent(normalized.lower())

    except ValueError:

        try:

            return SemanticZoomIntent[normalized]

        except KeyError:

            return next(iter(SemanticZoomIntent))



def get_zoom_level(intent: SemanticZoomIntent) -> float:
    zoom_map = {}

    for member in SemanticZoomIntent:

        if "detail" in member.value:

            zoom_map[member] = 2.0

        elif "overview" in member.value:

            zoom_map[member] = 0.5

        else:

            zoom_map[member] = 1.0

    return zoom_map.get(intent, 1.0)


