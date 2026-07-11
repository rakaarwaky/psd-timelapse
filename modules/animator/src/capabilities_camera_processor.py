"""
Module: capabilities_camera_processor.py
"""

from typing import List

from .contract_animator_protocol import (
    AnimatorEntityBase,
    BaseAlignment,
    BaseAnimationCurve,
    BaseAnimationPlan,
    BaseDuration,
    BaseKeyframe,
    BaseMotionPath,
    BaseTemporalState,
    BaseTimeline,
    BaseVector2,
    BaseVirtualActor,
    CameraEntity,
    CameraEntityBase,
    CameraKeyframe,
    CameraSequence,
    EmotionalState,
    Keyframe,
    LayerEntity,
    MotionBlurSystem,
    SemanticZoomIntent,
    TimelineEntity,
    TimelineId,
    ViewportEntity,
    WorldEntity,
    WorldId,
    describe_module,
    describe_temporal_module,
    entity,
)

import math

# ============================================================
# SECTION: capabilities_camera_director
# ============================================================




    AnimatorEntityBase,
    BaseAlignment,
    BaseAnimationCurve,
    BaseAnimationPlan,
    BaseDuration,
    BaseKeyframe,
    BaseMotionPath,
    BaseTemporalState,
    BaseTimeline,
    BaseVector2,
    BaseVirtualActor,
    CameraEntity,
    CameraEntityBase,
    CameraKeyframe,
    CameraSequence,
    EmotionalState,
    LayerEntity,
    MotionBlurSystem,
    SemanticZoomIntent,
    TimelineEntity,
    TimelineId,
    ViewportEntity,
    WorldEntity,
    WorldId,
    describe_module,
    describe_temporal_module,


def direct_camera_for_layers(
    layers: List[LayerEntity],
    layer_durations: List[int],
    canvas_width: int,
    canvas_height: int,
    transition_frames: int = 12,
) -> CameraSequence:
    """
    Generate camera keyframes for a layer reveal sequence.

    For each layer:
        1. PAN to the layer center (transition_frames)
        2. ZOOM IN if the layer is small (<20% canvas)
        3. HOLD during the reveal
        4. ZOOM OUT briefly before moving to next

    Args:
        layers: Ordered layers (reveal sequence).
        layer_durations: Frame count per layer reveal.
        canvas_width: Canvas width.
        canvas_height: Canvas height.
        transition_frames: Frames for pan/zoom transitions.

    Returns:
        CameraSequence with all keyframes.
    """
    keyframes: List[CameraKeyframe] = []
    current_frame = 0
    canvas_area = canvas_width * canvas_height

    # Initial state: full canvas view
    cam_base = CameraEntityBase(zoom=1.0)
    world_id = WorldId("timelapse_world")
    world = WorldEntity(id=world_id, width=canvas_width, height=canvas_height)

    for i, layer in enumerate(layers):
        duration = layer_durations[i] if i < len(layer_durations) else 24

        # Get layer center and size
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

        # Compute zoom level
        zoom_intent = SemanticZoomIntent(zoom_level=1.0)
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

        # Keyframe 1: Start pan/zoom transition
        keyframes.append(
            CameraKeyframe(
                frame=current_frame,
                center_x=center_x,
                center_y=center_y,
                zoom=target_zoom,
                action_hint=hint,
        current_frame += transition_frames

        # Keyframe 2: Hold during reveal
        keyframes.append(
            CameraKeyframe(
                frame=current_frame,
                center_x=center_x,
                center_y=center_y,
                zoom=target_zoom,
                action_hint="hold",
        current_frame += duration

        # Context zoom-out every 5 layers
        if (i + 1) % 5 == 0 and i < len(layers) - 1:
            keyframes.append(
                CameraKeyframe(
                    frame=current_frame,
                    center_x=canvas_width / 2.0,
                    center_y=canvas_height / 2.0,
                    zoom=1.0,
                    action_hint="context_zoom_out",
            current_frame += transition_frames

    return CameraSequence(
        keyframes=keyframes,
        total_frames=current_frame,
        canvas_width=canvas_width,
        canvas_height=canvas_height,


def build_camera_entity(
    kf: CameraKeyframe,
    canvas_width: int,
    canvas_height: int,
) -> CameraEntity:
    """
    Build a CameraEntity from a keyframe.
    """
    viewport = ViewportEntity(
        width=canvas_width,
        height=canvas_height,
        zoom=kf.zoom,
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


def create_motion_blur_config(
    speed_px_per_frame: float,
    threshold: float = 5.0,
) -> MotionBlurSystem:
    """
    Configure motion blur based on camera movement speed.
    Fast pans get more blur, slow movements get none.
    """
    intensity = min(1.0, speed_px_per_frame / 50.0)
    enabled = speed_px_per_frame > threshold

    return MotionBlurSystem(
        enabled=enabled,
        intensity=round(intensity, 2),


def compute_pan_speed(
    kf_from: CameraKeyframe,
    kf_to: CameraKeyframe,
) -> float:
    """Compute camera pan speed in pixels per frame."""
    dx = kf_to.center_x - kf_from.center_x
    dy = kf_to.center_y - kf_from.center_y
    distance = math.sqrt(dx * dx + dy * dy)
    frame_diff = max(kf_to.frame - kf_from.frame, 1)
    return distance / frame_diff


def plan_virtual_actor_emotion(
    layer_complexity: float,
) -> EmotionalState:
    """
    Determine the virtual actor's emotional state from layer complexity.
    High complexity = focused, low = relaxed.
    """
    if layer_complexity > 0.7:
        return (
            EmotionalState.FOCUSED
            if hasattr(EmotionalState, "FOCUSED")
            else EmotionalState
    elif layer_complexity > 0.4:
        return (
            EmotionalState.NEUTRAL
            if hasattr(EmotionalState, "NEUTRAL")
            else EmotionalState
    else:
        return (
            EmotionalState.RELAXED
            if hasattr(EmotionalState, "RELAXED")
            else EmotionalState


def build_timeline_for_sequence(
    sequence: CameraSequence,
) -> TimelineEntity:
    """Build a timeline entity for the camera sequence."""
    tl_id = TimelineId(f"cam_tl_{sequence.total_frames}")
    entity = TimelineEntity(id=tl_id)

    # Temporal state tracking
    base_state = BaseTemporalState()
    base_timeline = BaseTimeline()
    base_plan = BaseAnimationPlan()
    base_curve = BaseAnimationCurve()
    base_kf = BaseKeyframe()
    base_dur = BaseDuration()
    base_v2 = BaseVector2()
    base_path = BaseMotionPath()
    base_align = BaseAlignment()
    base_actor = BaseVirtualActor()
    anim_base = AnimatorEntityBase()

    return entity


def get_camera_module_description() -> str:
    """Get module description using protocol helpers."""
    mod_desc = describe_module()
    temp_desc = describe_temporal_module()
    return f"Camera Director: {mod_desc} | {temp_desc}"


# ============================================================
# SECTION: capabilities_camera_entity_operator
# ============================================================



    CameraEntity,


def camera_to_summary(camera: CameraEntity) -> dict:
    """Konversi CameraEntity ke summary dict untuk debugging/logging."""
    return to_dto(camera)


def get_camera_zoom(camera: CameraEntity) -> float:
    """Ambil zoom level kamera saat ini."""
    return camera.zoom_level


def is_camera_locked(camera: CameraEntity) -> bool:
    """Cek apakah kamera terkunci (tidak bisa digerakkan)."""
    return camera.is_locked


def is_camera_animating(camera: CameraEntity) -> bool:
    """Cek apakah kamera sedang dalam transisi animasi."""
    return camera.is_animating


__all__ = [
    "camera_to_summary",
    "get_camera_zoom",
    "is_camera_locked",
    "is_camera_animating",
]


# ============================================================
# SECTION: capabilities_semantic_zoom_controller
# ============================================================



    SemanticZoomIntent,


def resolve_zoom_intent(raw: str) -> SemanticZoomIntent:
    """
    Normalisasi string input ke SemanticZoomIntent enum.
    Fallback ke default jika tidak dikenali.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return SemanticZoomIntent(normalized.lower())
    except ValueError:
        try:
            return SemanticZoomIntent[normalized]
        except KeyError:
            # Fallback ke member pertama
            return next(iter(SemanticZoomIntent))


def get_zoom_level(intent: SemanticZoomIntent) -> float:
    """
    Map SemanticZoomIntent ke zoom level numeric.
    """
    zoom_map = {}
    for member in SemanticZoomIntent:
        if "detail" in member.value:
            zoom_map[member] = 2.0
        elif "overview" in member.value:
            zoom_map[member] = 0.5
        else:
            zoom_map[member] = 1.0
    return zoom_map.get(intent, 1.0)


__all__ = ["resolve_zoom_intent", "get_zoom_level"]
