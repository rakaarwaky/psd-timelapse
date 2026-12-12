"""Stateless camera targeting, dynamic zoom, and 3D plane anchoring utility functions."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence

from modules.compositor.src.taxonomy_compositor_constant import (
    CAMERA_FOLLOW_THROUGH_FRAMES,
    CAMERA_ZOOM_MAX,
    CAMERA_ZOOM_MIN,
    DEFAULT_FOCAL_LENGTH,
    OUTRO_CAMERA_DRIFT_MAX,
    OUTRO_CAMERA_LEAD_FRAMES,
    OUTRO_CAMERA_RESIDUAL_ZOOM,
    OUTRO_CAMERA_SETTLE_FRAMES,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Scale3,
    SceneLayer,
    SceneTransform,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraTimeline,
    as_float,
    clean_layer_name,
)
from modules.scripting.src.taxonomy_scripting_constant import (
    INTRO_DURATION,
    INTRO_ZOOM_DURATION,
)


def _get_keyframes_from_layer(
    animator_layer: object, key: str
) -> Sequence[object] | None:
    """Extract a valid keyframe sequence from an animator layer."""
    if not isinstance(animator_layer, Mapping):
        return None
    raw_keyframes = animator_layer.get(key, [])
    if not isinstance(raw_keyframes, Sequence) or isinstance(
        raw_keyframes, (str, bytes)
    ):
        return None
    return raw_keyframes


def manifest_motion_keyframe(
    animator_layer: object, frame_index: int
) -> Mapping[str, object] | None:
    """Select the nearest Animator motion keyframe at a frame, clamped to range."""
    raw_keyframes = _get_keyframes_from_layer(animator_layer, "motion_keyframes")
    if not raw_keyframes:
        return None
    first_kf = raw_keyframes[0]
    if isinstance(first_kf, Mapping) and frame_index < as_float(
        first_kf.get("frame"), 0.0
    ):
        return first_kf
    last_kf = raw_keyframes[-1]
    if isinstance(last_kf, Mapping) and frame_index > as_float(
        last_kf.get("frame"), 0.0
    ):
        return last_kf
    for kf in reversed(raw_keyframes):
        if isinstance(kf, Mapping) and as_float(kf.get("frame"), 0.0) <= frame_index:
            return kf
    return first_kf if isinstance(first_kf, Mapping) else None


def camera_target_for_layer(
    manifest_layer: Mapping[str, object],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    animator_layers: Mapping[str, object],
    frame_index: int,
    scene_size: tuple[int, int],
    *,
    ease: Callable[[float], float],
    final_end_frame: int | None = None,
) -> tuple[float, float, float]:
    """Compute a camera target from native layer geometry and active motion.

    ``ease`` is the progress curve applied to the drag focus dive, injected by
    the capability that composes this utility: a utility file may not import
    another utility (AES201), so the shared silk curve arrives as a parameter.

    ``final_end_frame`` is the last animated layer's range end (the video's
    final frame). Only that layer eases its zoom out at the end; mid-timeline
    shots keep their framing until the camera pans to the next shot.
    """
    name = clean_layer_name(manifest_layer.get("name", ""))
    layer_id = str(manifest_layer.get("id", name))
    layer_data = layer_images.get(layer_id)
    if layer_data is None:
        return scene_size[0] / 2.0, scene_size[1] / 2.0, 1.0
    bounds, _ = layer_data
    center_x = (bounds[0] + bounds[2]) / 2.0
    center_y = (bounds[1] + bounds[3]) / 2.0
    layer_w = float(bounds[2] - bounds[0])
    layer_h = float(bounds[3] - bounds[1])
    anim_type = str(manifest_layer.get("animation_type", "none")).lower()
    if anim_type == "none":
        return center_x, center_y, 1.0

    if anim_type == "brush":
        animator_layer = animator_layers.get(str(manifest_layer.get("id", name)), {})
        keyframe = manifest_motion_keyframe(animator_layer, frame_index)
        if keyframe:
            center_x = as_float(keyframe.get("x"), center_x)
            center_y = as_float(keyframe.get("y"), center_y)
    elif anim_type == "drag":
        # Camera focus-dive follows the layer's ACTUAL entrance direction so
        # the camera leads the layer on-screen instead of moving against it.
        # The layer enters from its `source_direction` edge, settles into the
        # layer center by the range end; the camera therefore starts framed
        # on the source edge and glides to the center over the same ease the
        # layer motion uses. A hardcoded downward bias (+300, pre-fix) made
        # every shot lead the camera to the BOTTOM edge — matching the layer
        # only when source_direction was already "bottom" and moving the
        # camera against the layer for "top" / diagonal entrances.
        source_dir = str(
            manifest_layer.get("source_direction", "center")
        ).lower()
        raw_vr = manifest_layer.get("visible_range")
        if isinstance(raw_vr, (list, tuple)) and len(raw_vr) == 2:
            v_start, v_end = int(raw_vr[0]), int(raw_vr[1])
            duration = max(1, v_end - v_start)
            prog = min(1.0, max(0.0, (frame_index - v_start) / duration))
            # Lead the camera toward the layer's source edge so the camera
            # travels with the layer instead of feeling "stuck" near center.
            # Offset scales with the layer footprint (not a fixed px constant),
            # so small layers get a small lead and large layers a clear one.
            # 1.0 = one full layer-size lead (stronger travel); keep it tied to
            # layer size so the framing stays proportional to the subject.
            offset_y = max(1.0, layer_h * 1.0)
            offset_x = max(1.0, layer_w * 1.0)
            start_focus_x = center_x
            start_focus_y = center_y
            if "bottom" in source_dir:
                start_focus_y = center_y + offset_y
            elif "top" in source_dir:
                start_focus_y = center_y - offset_y
            if "right" in source_dir:
                start_focus_x = center_x + offset_x
            elif "left" in source_dir:
                start_focus_x = center_x - offset_x
            # "center" keeps both axes at the layer center (no lead).
            center_x = start_focus_x + (center_x - start_focus_x) * ease(prog)
            center_y = start_focus_y + (center_y - start_focus_y) * ease(prog)

    diag = math.hypot(layer_w, layer_h)
    scene_diag = math.hypot(float(scene_size[0]), float(scene_size[1]))
    rel_size = diag / max(scene_diag, 1.0)

    # Active action layers (brush or drag) maintain dynamic tracking zoom
    zoom = 2.5 + max(0.0, min(0.7, (0.5 - rel_size) * 2.0))

    raw_vr = manifest_layer.get("visible_range")
    if (
        final_end_frame is not None
        and isinstance(raw_vr, (list, tuple))
        and len(raw_vr) == 2
    ):
        end_frame = int(raw_vr[1])
        # The final shot keeps some residual energy instead of snapping from a
        # close-up to a mathematically exact overview. It starts pulling back
        # before the action ends, drifts a few pixels opposite the composition,
        # and settles exactly during the outro hold. No user tuning required.
        if end_frame >= final_end_frame:
            outro_start = end_frame - OUTRO_CAMERA_LEAD_FRAMES
            if frame_index > outro_start:
                t = min(
                    1.0,
                    max(
                        0.0,
                        (frame_index - outro_start) / OUTRO_CAMERA_SETTLE_FRAMES,
                    ),
                )
                smooth = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
                residual = math.sin(math.pi * t)
                zoom = (
                    zoom * (1.0 - smooth)
                    + smooth
                    + OUTRO_CAMERA_RESIDUAL_ZOOM * residual
                )
                scene_center_x = scene_size[0] / 2.0
                scene_center_y = scene_size[1] / 2.0
                drift_x = max(
                    -OUTRO_CAMERA_DRIFT_MAX,
                    min(
                        OUTRO_CAMERA_DRIFT_MAX,
                        (scene_center_x - center_x) * 0.06,
                    ),
                )
                drift_y = max(
                    -OUTRO_CAMERA_DRIFT_MAX,
                    min(
                        OUTRO_CAMERA_DRIFT_MAX,
                        (scene_center_y - center_y) * 0.04,
                    ),
                )
                # A centered hero still receives a visible but restrained
                # diagonal fallback rather than stopping dead.
                if abs(drift_x) < 1.0:
                    drift_x = OUTRO_CAMERA_DRIFT_MAX * 0.35
                if abs(drift_y) < 1.0:
                    drift_y = -OUTRO_CAMERA_DRIFT_MAX * 0.2
                center_x += drift_x * residual
                center_y += drift_y * residual

    return center_x, center_y, zoom


def _spring_progress(progress: float) -> float:
    """Return normalized critically damped motion with no oscillation."""
    clamped = min(max(progress, 0.0), 1.0)
    response = 6.0
    raw = 1.0 - (1.0 + response * clamped) * math.exp(-response * clamped)
    end = 1.0 - (1.0 + response) * math.exp(-response)
    return min(1.0, max(0.0, raw / end))


def _layer_transition_weights(
    timeline: CameraTimeline,
    frame_index: int,
    transition_frames: int = 15,
) -> dict[int, float]:
    """Compute blending weights between adjacent animated layers across transitions.

    The animated ranges come from the scene's prebuilt ``CameraTimeline`` —
    re-parsing every manifest layer here (and again in the sampler above) on
    each frame was part of the O(frames x layers) timeline rebuild.
    """
    animated = timeline.animated
    if not animated:
        return {}
    for i in range(len(animated) - 1):
        curr_idx, _, current_end = animated[i]
        next_idx, next_start, _ = animated[i + 1]
        # The pan into the next shot occupies the frames leading into that
        # shot's start. With contiguous ranges this is the current range's
        # tail (the historical behaviour); with a shot-transition hold the
        # camera parks on the finished design first and only moves during
        # the final frames of the hold.
        trans_end = next_start
        # AN-18: automatically direct the pan from available hold time. Short
        # gaps remain responsive; longer gaps let the heavier camera breathe.
        available_hold = max(0, next_start - current_end)
        directed_frames = min(transition_frames + 9, max(12, available_hold))
        trans_start = max(0, next_start - directed_frames)
        if trans_start <= frame_index <= trans_end and trans_end > trans_start:
            t = (frame_index - trans_start) / (trans_end - trans_start)
            # AN-15/18: a critically damped camera behaves like a weighted
            # physical rig and settles before the next reveal takes focus.
            w_next = _spring_progress(t)
            w_curr = 1.0 - w_next
            return {curr_idx: w_curr, next_idx: w_next}
    for idx, start, end in animated:
        if start <= frame_index <= end:
            return {idx: 1.0}
    # No range contains the frame — a shot-transition hold gap. Keep the most
    # recently started animated layer framed so the finished design stays on
    # screen instead of jumping to the timeline's last shot.
    for idx, start, _end in reversed(animated):
        if start <= frame_index:
            return {idx: 1.0}
    return {animated[0][0]: 1.0}


def compute_frame_camera_state(
    manifest_layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    animator_layers: Mapping[str, object],
    frame_index: int,
    scene_size: tuple[int, int],
    scene_origin: tuple[int, int],
    scene_scale: float,
    camera_distance: float,
    target_center: tuple[float, float] = (540.0, 808.5),
    output_size: tuple[int, int] = (1080, 1920),
    focal_length: float = DEFAULT_FOCAL_LENGTH,
    *,
    ease: Callable[[float], float],
    timeline: CameraTimeline | None = None,
) -> CameraState:
    """Compute camera target and position for the active frame with smooth transitions.

    ``ease`` is the progress curve forwarded to :func:`camera_target_for_layer`;
    like the callee it is injected by the composing capability, because a
    utility file may not import another utility (AES201).

    ``timeline`` is the scene-scoped animated-layer timeline built once per
    scene (``CameraTimeline.from_manifest_layers``) and reused by every frame
    sample — including the intro recursion below. Callers that sample a scene
    repeatedly pass it; one-shot callers may omit it and the timeline is built
    for this call. Sampling semantics are identical either way: the timeline
    is a pure parse of ``manifest_layers``.
    """
    if timeline is None:
        timeline = CameraTimeline.from_manifest_layers(manifest_layers)
    animated = timeline.animated

    if animated and frame_index < animated[0][1]:
        first_start = animated[0][1]
        if first_start > 0:
            # Intro (FR-003): a still opening beat on the neutral full-product
            # overview for INTRO_DURATION, then a zoom-in glide into the first
            # shot's framing over INTRO_ZOOM_DURATION. The split between the
            # two phases is derived from the constants' ratio, so it holds at
            # any fps without plumbing one in here.
            still_frames = min(
                first_start,
                round(
                    first_start
                    * INTRO_DURATION
                    / (INTRO_DURATION + INTRO_ZOOM_DURATION)
                ),
            )
            target_cam = compute_frame_camera_state(
                manifest_layers,
                layer_images,
                animator_layers,
                first_start,
                scene_size,
                scene_origin,
                scene_scale,
                camera_distance,
                target_center,
                output_size,
                focal_length,
                ease=ease,
                timeline=timeline,
            )
            zoom_frames = max(1, first_start - still_frames)
            t = (
                0.0
                if frame_index < still_frames
                else ((frame_index - still_frames) / zoom_frames)
            )
            t = min(1.0, max(0.0, t))
            blend = _spring_progress(t)
            cur_x = target_cam.position.x * blend
            cur_y = target_cam.position.y * blend
            cur_z = camera_distance * (1.0 - blend) + target_cam.position.z * blend
            return CameraState(
                position=Vector3(cur_x, cur_y, cur_z),
                target=Vector3(cur_x, cur_y, 0.0),
                focal_length=focal_length,
            )

    # AN-05: let the artwork lead and the heavier camera arrive a few frames
    # later. Sampling a deterministic earlier timeline pose gives follow-through
    # without mutable smoothing state, preserving random-access frame rendering.
    tracking_frame = max(0, frame_index - CAMERA_FOLLOW_THROUGH_FRAMES)
    weights = _layer_transition_weights(timeline, tracking_frame)
    if not weights:
        return CameraState(
            position=Vector3(0.0, 0.0, camera_distance),
            target=Vector3(),
            focal_length=focal_length,
        )
    # Only the last animated layer closes the video with a zoom-out; earlier
    # shots hold their framing through the shot-transition hold. The final
    # action and its range are part of the scene timeline, not re-derived
    # from the manifest on every frame.
    final_end_frame = timeline.final_end_frame
    total_focus_x = 0.0
    total_focus_y = 0.0
    total_zoom = 0.0
    for idx, weight in weights.items():
        fx, fy, zoom = camera_target_for_layer(
            manifest_layers[idx],
            layer_images,
            animator_layers,
            tracking_frame,
            scene_size,
            ease=ease,
            final_end_frame=final_end_frame,
        )
        total_focus_x += fx * weight
        total_focus_y += fy * weight
        total_zoom += zoom * weight

    limited_zoom = min(max(total_zoom, CAMERA_ZOOM_MIN), CAMERA_ZOOM_MAX)
    cz = camera_distance / limited_zoom

    focal_px = (focal_length / 36.0) * output_size[1]

    dx = total_focus_x - scene_origin[0] - scene_size[0] / 2.0
    dy = scene_size[1] / 2.0 - (total_focus_y - scene_origin[1])

    anchor_y = (output_size[1] / 2.0 - target_center[1]) / focal_px * camera_distance
    anchor_x = (target_center[0] - output_size[0] / 2.0) / focal_px * camera_distance

    layer_world_x = dx * scene_scale + anchor_x
    layer_world_y = dy * scene_scale + anchor_y

    target_cx = (
        layer_world_x - (target_center[0] - output_size[0] / 2.0) * cz / focal_px
    )
    target_cy = (
        layer_world_y - (output_size[1] / 2.0 - target_center[1]) * cz / focal_px
    )

    # The outro recenter shares the pull-back's clock: the lateral move to the
    # scene center runs on the SAME progress that eases the zoom out, so the
    # camera retreats diagonally from the first outro frame instead of dollying
    # straight back and only sliding sideways once the zoom has nearly settled.
    # Mid-timeline shots keep the zoom-gated pan (no lateral drift on a hold).
    outro_progress: float | None = None
    if final_end_frame is not None:
        final_layer_range = timeline.final_layer_range
        if final_layer_range is not None and final_layer_range[1] >= final_end_frame:
            outro_start = final_end_frame - OUTRO_CAMERA_LEAD_FRAMES
            if frame_index > outro_start:
                outro_progress = min(
                    1.0,
                    max(
                        0.0,
                        (frame_index - outro_start) / OUTRO_CAMERA_SETTLE_FRAMES,
                    ),
                )
    if outro_progress is not None:
        pan_scale = 1.0 - outro_progress
    else:
        pan_scale = min(1.0, max(0.0, (limited_zoom - 1.0) / 0.5))
    pan_x = target_cx * pan_scale
    pan_y = target_cy * pan_scale

    target = Vector3(pan_x, pan_y, 0.0)
    return CameraState(
        position=Vector3(
            pan_x,
            pan_y,
            cz,
        ),
        target=target,
        focal_length=focal_length,
    )


def scale_scene_layers(
    layers: Sequence[SceneLayer], scale: float
) -> tuple[SceneLayer, ...]:
    """Scale every scene layer transform around the camera center."""
    return tuple(
        SceneLayer(
            layer_id=layer.layer_id,
            name=layer.name,
            kind=layer.kind,
            texture_path=layer.texture_path,
            transform=SceneTransform(
                position=Vector3(
                    layer.transform.position.x * scale,
                    layer.transform.position.y * scale,
                    layer.transform.position.z,
                ),
                rotation=layer.transform.rotation,
                scale=Scale3(
                    layer.transform.scale.x * scale,
                    layer.transform.scale.y * scale,
                    layer.transform.scale.z,
                ),
            ),
            opacity=layer.opacity,
            blend_mode=layer.blend_mode,
            mask_texture_path=layer.mask_texture_path,
            visible=layer.visible,
            image_data=layer.image_data,
        )
        for layer in layers
    )


def anchor_scene_layers(
    layers: Sequence[SceneLayer], anchors_by_z: Mapping[float, Vector3]
) -> tuple[SceneLayer, ...]:
    """Anchor every scaled plane to its depth-specific camera anchor."""
    anchored: list[SceneLayer] = []
    for layer in layers:
        anchor = anchors_by_z.get(layer.transform.position.z)
        if anchor is None:
            raise ValueError(
                f"Missing camera anchor for layer depth {layer.transform.position.z}"
            )
        position = layer.transform.position
        anchored.append(
            SceneLayer(
                layer.layer_id,
                layer.name,
                layer.kind,
                layer.texture_path,
                SceneTransform(
                    position=Vector3(
                        position.x + anchor.x, position.y + anchor.y, position.z
                    ),
                    rotation=layer.transform.rotation,
                    scale=layer.transform.scale,
                ),
                layer.opacity,
                layer.blend_mode,
                layer.mask_texture_path,
                layer.visible,
                layer.image_data,
            )
        )
    return tuple(anchored)


def world_anchor_for_output_point(
    output_size: tuple[int, int],
    output_point: tuple[float, float],
    camera: CameraState,
    plane_z: float,
) -> Vector3:
    """Intersect the camera ray through an output pixel with a world-Z plane."""
    width, height = output_size
    fx = camera.target.x - camera.position.x
    fy = camera.target.y - camera.position.y
    fz = camera.target.z - camera.position.z
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fl <= 0.0:
        raise ValueError("Camera target and position cannot be identical")
    forward = (fx / fl, fy / fl, fz / fl)

    rx = forward[1] * camera.up.z - forward[2] * camera.up.y
    ry = forward[2] * camera.up.x - forward[0] * camera.up.z
    rz = forward[0] * camera.up.y - forward[1] * camera.up.x
    rl = math.sqrt(rx * rx + ry * ry + rz * rz)
    if rl <= 0.0:
        raise ValueError("Camera up vector is collinear with forward direction")
    right = (rx / rl, ry / rl, rz / rl)

    up = (
        right[1] * forward[2] - right[2] * forward[1],
        right[2] * forward[0] - right[0] * forward[2],
        right[0] * forward[1] - right[1] * forward[0],
    )

    fov = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
    aspect = width / height
    ndc_x = 2.0 * output_point[0] / width - 1.0
    ndc_y = 1.0 - 2.0 * output_point[1] / height
    hx = ndc_x * math.tan(fov / 2.0) * aspect
    vy = ndc_y * math.tan(fov / 2.0)

    dx = forward[0] + right[0] * hx + up[0] * vy
    dy = forward[1] + right[1] * hx + up[1] * vy
    dz = forward[2] + right[2] * hx + up[2] * vy
    dl = math.sqrt(dx * dx + dy * dy + dz * dz)
    if dl <= 0.0 or abs(dz) <= 1e-6:
        raise ValueError("Camera ray direction is degenerate or parallel to plane")
    dx, dy, dz = dx / dl, dy / dl, dz / dl

    distance = (plane_z - camera.position.z) / dz
    if distance <= 0.0:
        raise ValueError("Intersection plane lies behind the camera")

    return Vector3(
        camera.position.x + dx * distance,
        camera.position.y + dy * distance,
        plane_z,
    )


def world_to_output_point(
    output_size: tuple[int, int],
    camera: CameraState,
    world: tuple[float, float, float],
) -> tuple[float, float]:
    """Project one world point to output pixels for the frame's camera.

    Closed form of ``perspective @ look_at`` for this pipeline's cameras:
    forward is always -Z (target shares the camera x/y), so the projected
    pixel is ``center + world_offset * K / depth`` with ``K =
    focal_length * height / 36`` — the renderer's pinhole constant.
    """
    width, height = output_size
    depth = camera.position.z - world[2]
    if depth <= 0.0:
        raise ValueError("World point lies behind the camera")
    pinhole = camera.focal_length * height / 36.0
    return (
        width / 2.0 + (world[0] - camera.position.x) * pinhole / depth,
        height / 2.0 - (world[1] - camera.position.y) * pinhole / depth,
    )


__all__ = [
    "anchor_scene_layers",
    "camera_target_for_layer",
    "compute_frame_camera_state",
    "manifest_motion_keyframe",
    "scale_scene_layers",
    "world_anchor_for_output_point",
    "world_to_output_point",
]
