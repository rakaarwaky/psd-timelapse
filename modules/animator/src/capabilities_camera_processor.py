"""
Purpose: Processes camera keyframes, semantic zoom intents, and viewport transforms for animation.
"""
import math
from typing import List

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
    LayerEntity,
    MotionBlurSystem,
    ViewportEntity,
    WorldId,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity
from modules.shared.src.animator.taxonomy_animator_constant import (
    CAMERA_CONTEXT_INTERVAL,
    COVERAGE_DETAIL_THRESHOLD,
    COVERAGE_WIDE_THRESHOLD,
    COVERAGE_ZOOM_THRESHOLD,
    DEFAULT_CAMERA_WORLD_ID,
    DEFAULT_LAYER_DURATION_FRAMES,
    DEFAULT_TRANSITION_FRAMES,
    MOTION_BLUR_SPEED_DIVISOR,
    MOTION_BLUR_THRESHOLD,
    OPACITY_FULL,
    ZOOM_DEFAULT_LEVEL,
    ZOOM_DETAIL_CAP,
    ZOOM_DETAIL_FACTOR,
    ZOOM_DETAIL_LEVEL,
    ZOOM_IN_CAP,
    ZOOM_IN_FACTOR,
    ZOOM_OVERVIEW_LEVEL,
    ZOOM_PAN_FACTOR,
)


class CameraDirector(CameraDirectorProtocol):

    @staticmethod
    def direct_camera_for_layers(
        layers: List[LayerEntity],
        layer_durations: List[int],
        canvas_width: int,
        canvas_height: int,
        transition_frames: int = DEFAULT_TRANSITION_FRAMES,
    ) -> CameraSequence:
        keyframes: List[CameraKeyframe] = []
        current_frame = 0
        canvas_area = canvas_width * canvas_height
        for i, layer in enumerate(layers):
            duration = layer_durations[i] if i < len(layer_durations) else DEFAULT_LAYER_DURATION_FRAMES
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
            if coverage < COVERAGE_DETAIL_THRESHOLD:
                target_zoom = min(ZOOM_DETAIL_CAP, canvas_width / (lw * ZOOM_DETAIL_FACTOR))
                hint = "zoom_in_detail"
            elif coverage < COVERAGE_ZOOM_THRESHOLD:
                target_zoom = min(ZOOM_IN_CAP, canvas_width / (lw * ZOOM_IN_FACTOR))
                hint = "zoom_in"
            elif coverage > COVERAGE_WIDE_THRESHOLD:
                target_zoom = ZOOM_DEFAULT_LEVEL
                hint = "hold_wide"
            else:
                target_zoom = max(ZOOM_DEFAULT_LEVEL, canvas_width / (lw * ZOOM_PAN_FACTOR))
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
            if (i + 1) % CAMERA_CONTEXT_INTERVAL == 0 and i < len(layers) - 1:
                keyframes.append(
                    CameraKeyframe(
                        frame=current_frame,
                        center_x=canvas_width / 2.0,
                        center_y=canvas_height / 2.0,
                        zoom=ZOOM_DEFAULT_LEVEL,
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

    @staticmethod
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
        world_id = WorldId(DEFAULT_CAMERA_WORLD_ID)
        world = WorldEntity(id=world_id, width=canvas_width, height=canvas_height)
        return CameraEntity(
            x=kf.center_x,
            y=kf.center_y,
            zoom=kf.zoom,
            viewport=viewport,
            world=world,
            base=base,
        )

    @staticmethod
    def create_motion_blur_config(
        speed_px_per_frame: float,
        threshold: float = MOTION_BLUR_THRESHOLD,
    ) -> MotionBlurSystem:
        intensity = min(OPACITY_FULL, speed_px_per_frame / MOTION_BLUR_SPEED_DIVISOR)
        enabled = speed_px_per_frame > threshold
        return MotionBlurSystem(
            enabled=enabled,
            intensity=round(intensity, 2),
        )

    @staticmethod
    def compute_pan_speed(
        kf_from: CameraKeyframe,
        kf_to: CameraKeyframe,
    ) -> float:
        dx = kf_to.center_x - kf_from.center_x
        dy = kf_to.center_y - kf_from.center_y
        distance = math.sqrt(dx * dx + dy * dy)
        frame_diff = max(kf_to.frame - kf_from.frame, 1)
        return distance / frame_diff

    @staticmethod
    def camera_to_summary(state: CameraEntity) -> dict:
        return {
            "zoom": state.zoom,
            "center": (state.x, state.y),
            "is_animating": state.is_animating,
            "is_locked": state.is_locked,
        }

    @staticmethod
    def resolve_zoom_intent(raw: str) -> SemanticZoomIntent:
        normalized = raw.strip().upper().replace(" ", "_")
        try:
            return SemanticZoomIntent[normalized]
        except KeyError:
            try:
                return SemanticZoomIntent(raw.strip().lower())
            except ValueError:
                try:
                    return SemanticZoomIntent[normalized]
                except KeyError:
                    return next(iter(SemanticZoomIntent))

    @staticmethod
    def get_zoom_level(intent: SemanticZoomIntent) -> float:
        zoom_map = {}
        for member in SemanticZoomIntent:
            if "detail" in member.value:
                zoom_map[member] = ZOOM_DETAIL_LEVEL
            elif "overview" in member.value:
                zoom_map[member] = ZOOM_OVERVIEW_LEVEL
            else:
                zoom_map[member] = ZOOM_DEFAULT_LEVEL
        return zoom_map.get(intent, ZOOM_DEFAULT_LEVEL)
