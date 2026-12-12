"""Adaptive camera-relative temporal supersampling in linear light."""

from collections.abc import Sequence

import numpy as np

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Rotation3,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneTransform,
    Vector3,
)
from modules.renderer.src.taxonomy_renderer_constant import (
    MOTION_BLUR_CHUNK_ROWS,
    MOTION_BLUR_GAMMA,
    MOTION_BLUR_HIGH_VELOCITY_PX,
    MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO,
    MOTION_BLUR_LOW_VELOCITY_PX,
)
from modules.renderer.src.taxonomy_renderer_vo import look_at, perspective

_LINEAR_LUT = (np.arange(256, dtype=np.float32) / 255.0) ** MOTION_BLUR_GAMMA


def _mix(start: float, end: float, progress: float) -> float:
    return start + (end - start) * progress


def _vector(start: Vector3, end: Vector3, progress: float) -> Vector3:
    return Vector3(
        _mix(start.x, end.x, progress),
        _mix(start.y, end.y, progress),
        _mix(start.z, end.z, progress),
    )


def _transform(
    start: SceneTransform, end: SceneTransform, progress: float
) -> SceneTransform:
    return SceneTransform(
        position=_vector(start.position, end.position, progress),
        rotation=Rotation3(
            _mix(start.rotation.x, end.rotation.x, progress),
            _mix(start.rotation.y, end.rotation.y, progress),
            _mix(start.rotation.z, end.rotation.z, progress),
        ),
        scale=Scale3(
            _mix(start.scale.x, end.scale.x, progress),
            _mix(start.scale.y, end.scale.y, progress),
            _mix(start.scale.z, end.scale.z, progress),
        ),
    )


def _camera(start: CameraState, end: CameraState, progress: float) -> CameraState:
    return CameraState(
        position=_vector(start.position, end.position, progress),
        target=_vector(start.target, end.target, progress),
        up=_vector(start.up, end.up, progress),
        focal_length=_mix(start.focal_length, end.focal_length, progress),
        near_clip=end.near_clip,
        far_clip=end.far_clip,
    )


def interpolate_scene_frame(
    start: SceneFrame, end: SceneFrame, progress: float
) -> SceneFrame:
    """Build one true geometry/camera subframe inside a shutter interval."""
    clamped = min(max(progress, 0.0), 1.0)
    start_layers = {layer.layer_id: layer for layer in start.layers}
    layers: list[SceneLayer] = []
    for end_layer in end.layers:
        start_layer = start_layers.get(end_layer.layer_id)
        if start_layer is None:
            layers.append(end_layer)
            continue
        # Opacity is a content property, not a motion property: a layer whose
        # transform is unchanged between the two shutter frames is static, and
        # its opacity must not be smeared by the temporal blend (which would
        # dilute a short opacity dip centred on this frame).  Only interpolate
        # opacity when the layer actually moved.
        moved = (
            start_layer.transform.position.x != end_layer.transform.position.x
            or start_layer.transform.position.y != end_layer.transform.position.y
            or start_layer.transform.position.z != end_layer.transform.position.z
        )
        opacity = (
            _mix(start_layer.opacity, end_layer.opacity, clamped)
            if moved
            else end_layer.opacity
        )
        layers.append(
            SceneLayer(
                layer_id=end_layer.layer_id,
                name=end_layer.name,
                kind=end_layer.kind,
                texture_path=end_layer.texture_path,
                transform=_transform(
                    start_layer.transform, end_layer.transform, clamped
                ),
                opacity=opacity,
                blend_mode=end_layer.blend_mode,
                mask_texture_path=end_layer.mask_texture_path,
                visible=end_layer.visible,
                image_data=end_layer.image_data,
            )
        )
    return SceneFrame(
        layers=tuple(layers),
        camera=_camera(start.camera, end.camera, clamped),
        output_size=end.output_size,
        frame_index=end.frame_index,
    )


def _has_temporal_discontinuity(start: SceneFrame, end: SceneFrame) -> bool:
    """Detect cuts/spawns that have no physically meaningful intermediate pose."""
    start_layers = {layer.layer_id: layer for layer in start.layers}
    end_layers = {layer.layer_id: layer for layer in end.layers}
    if start_layers.keys() != end_layers.keys():
        return True
    return any(
        start_layers[layer_id].visible != end_layers[layer_id].visible
        for layer_id in end_layers
    )


def _project_layer_center(
    frame: SceneFrame, layer: SceneLayer
) -> tuple[float, float] | None:
    """Project one plane origin to output pixels for relative-motion measurement."""
    world = np.array(
        [
            layer.transform.position.x,
            layer.transform.position.y,
            layer.transform.position.z,
            1.0,
        ],
        dtype=np.float32,
    )
    clip = perspective(frame.camera, frame.output_size) @ look_at(frame.camera) @ world
    if abs(float(clip[3])) <= 1e-6:
        return None
    ndc_x = float(clip[0] / clip[3])
    ndc_y = float(clip[1] / clip[3])
    width, height = frame.output_size
    return (ndc_x + 1.0) * width * 0.5, (1.0 - ndc_y) * height * 0.5


def _relative_screen_velocity(start: SceneFrame, end: SceneFrame) -> float:
    """Return maximum projected plane displacement relative to the live camera."""
    start_layers = {layer.layer_id: layer for layer in start.layers if layer.visible}
    maximum = 0.0
    for end_layer in end.layers:
        start_layer = start_layers.get(end_layer.layer_id)
        if start_layer is None or not end_layer.visible:
            continue
        first = _project_layer_center(start, start_layer)
        last = _project_layer_center(end, end_layer)
        if first is None or last is None:
            continue
        maximum = max(maximum, float(np.hypot(last[0] - first[0], last[1] - first[1])))
    return maximum


def _has_keyframe_boundary(
    previous: SceneFrame, current: SceneFrame, following: SceneFrame
) -> bool:
    """Detect a pose discontinuity (keyframe start/stop) inside the shutter.

    A centered shutter blends three real frames, so a keyframe that begins or
    ends *between* them smears the just-before pose into the frame at the
    boundary. Brush-reveal layers hold their resting pose at the keyframe and
    only start moving on the next frame, so one adjacent segment is near-zero
    while the other moves — the per-segment velocity ratio is discontinuous.
    A genuine uniform pan moves both segments about equally, so the ratio
    stays near 1 and the shutter keeps sampling.
    """
    prev_vel = _relative_screen_velocity(previous, current)
    next_vel = _relative_screen_velocity(current, following)
    slower, faster = (prev_vel, next_vel) if prev_vel <= next_vel else (next_vel, prev_vel)
    if slower <= MOTION_BLUR_LOW_VELOCITY_PX:
        return faster >= MOTION_BLUR_LOW_VELOCITY_PX
    return faster / slower >= MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO


def centered_shutter_samples(
    previous: SceneFrame | None,
    current: SceneFrame,
    following: SceneFrame | None,
) -> tuple[tuple[SceneFrame, ...], tuple[float, ...]]:
    """Choose 1/3/5 centered shutter samples from relative screen velocity."""
    if previous is None or following is None:
        return (current,), (1.0,)
    if (
        previous.output_size != current.output_size
        or following.output_size != current.output_size
        or _has_temporal_discontinuity(previous, current)
        or _has_temporal_discontinuity(current, following)
        or _has_keyframe_boundary(previous, current, following)
    ):
        return (current,), (1.0,)

    velocity = max(
        _relative_screen_velocity(previous, current),
        _relative_screen_velocity(current, following),
    )
    if velocity < MOTION_BLUR_LOW_VELOCITY_PX:
        return (current,), (1.0,)
    if velocity < MOTION_BLUR_HIGH_VELOCITY_PX:
        return (
            interpolate_scene_frame(previous, current, 0.85),
            current,
            interpolate_scene_frame(current, following, 0.15),
        ), (0.20, 0.60, 0.20)
    # 5→3 sub-samples: at 6100×6100 the 5-sample path is the dominant
    # GPU-work multiplier (5 full-canvas rasterizes + 5× readback/accumulate).
    # 3 samples at the same shutter interval keeps motion blur quality while
    # cutting per-frame GPU work by 40%.
    return (
        interpolate_scene_frame(previous, current, 0.85),
        current,
        interpolate_scene_frame(current, following, 0.15),
    ), (0.15, 0.70, 0.15)


def shutter_sample_pairs(
    previous: SceneFrame | None,
    current: SceneFrame,
    following: SceneFrame | None,
    n_samples: int,
) -> list[tuple[SceneFrame, SceneFrame, float]]:
    """Return (start, end, progress) triples matching *n_samples* shutter samples.

    The triples describe where each sub-sample sits between two real frames,
    so a GPU rasterizer can lerp the model matrices directly without building
    a new SceneFrame on the CPU.

    - 1 sample:  (current, current, 1.0) — the frame itself
    - 3 samples: (previous, current, 0.85), (current, current, 1.0),
                 (current, following, 0.15)
    - 5 samples: (previous, current, 0.80), (previous, current, 0.90),
                 (current, current, 1.0), (current, following, 0.10),
                 (current, following, 0.20)
    """
    if n_samples == 1:
        return [(current, current, 1.0)]
    if n_samples == 3:
        if previous is None or following is None:
            raise ValueError("3-sample shutter requires previous and following frames")
        return [
            (previous, current, 0.85),
            (current, current, 1.0),
            (current, following, 0.15),
        ]
    if n_samples == 5:
        if previous is None or following is None:
            raise ValueError("5-sample shutter requires previous and following frames")
        return [
            (previous, current, 0.80),
            (previous, current, 0.90),
            (current, current, 1.0),
            (current, following, 0.10),
            (current, following, 0.20),
        ]
    raise ValueError(f"shutter_sample_pairs: unsupported sample count {n_samples}")


def accumulate_linear_light(
    samples: Sequence[bytes],
    weights: Sequence[float],
    width: int,
    height: int,
) -> bytes:
    """Combine raster samples with a weighted shutter curve in linear light."""
    if not samples or len(samples) != len(weights):
        raise ValueError("motion blur requires matching samples and weights")
    expected = width * height * 4
    if any(len(sample) != expected for sample in samples):
        raise ValueError("motion-blur sample must contain width*height*4 RGBA bytes")
    total_weight = float(sum(weights))
    if total_weight <= 0.0:
        raise ValueError("motion-blur weights must have a positive sum")
    if len(samples) == 1:
        return samples[0]

    normalized = tuple(weight / total_weight for weight in weights)
    views = [
        np.frombuffer(sample, dtype=np.uint8).reshape(height, width, 4)
        for sample in samples
    ]
    output = np.empty_like(views[-1])
    for top in range(0, height, MOTION_BLUR_CHUNK_ROWS):
        bottom = min(height, top + MOTION_BLUR_CHUNK_ROWS)
        linear = np.zeros((bottom - top, width, 3), dtype=np.float32)
        alpha = np.zeros((bottom - top, width), dtype=np.float32)
        for view, weight in zip(views, normalized):
            linear += _LINEAR_LUT[view[top:bottom, :, :3]] * weight
            alpha += view[top:bottom, :, 3].astype(np.float32) * weight
        output[top:bottom, :, :3] = np.clip(
            np.rint(linear ** (1.0 / MOTION_BLUR_GAMMA) * 255.0), 0.0, 255.0
        ).astype(np.uint8)
        output[top:bottom, :, 3] = np.clip(np.rint(alpha), 0.0, 255.0).astype(np.uint8)
    return output.tobytes()


def accumulate_linear_light_np(
    samples: Sequence[np.ndarray],
    weights: Sequence[float],
) -> bytes:
    """Weighted linear-light accumulation of numpy arrays (top-to-bottom RGBA uint8).

    Same algorithm as ``accumulate_linear_light`` but the input is already a
    numpy view (from ``render_batch_np``), skipping the ``np.frombuffer`` +
    ``reshape`` step. Returns the final RGBA bytes.
    """
    if not samples or len(samples) != len(weights):
        raise ValueError("motion blur requires matching samples and weights")
    if len(samples) == 1:
        return samples[0].tobytes()
    total_weight = float(sum(weights))
    if total_weight <= 0.0:
        raise ValueError("motion-blur weights must have a positive sum")
    normalized = tuple(weight / total_weight for weight in weights)
    height, width, _ = samples[0].shape
    output = np.empty_like(samples[0])
    for top in range(0, height, MOTION_BLUR_CHUNK_ROWS):
        bottom = min(height, top + MOTION_BLUR_CHUNK_ROWS)
        linear = np.zeros((bottom - top, width, 3), dtype=np.float32)
        alpha = np.zeros((bottom - top, width), dtype=np.float32)
        for view, weight in zip(samples, normalized):
            linear += _LINEAR_LUT[view[top:bottom, :, :3]] * weight
            alpha += view[top:bottom, :, 3].astype(np.float32) * weight
        output[top:bottom, :, :3] = np.clip(
            np.rint(linear ** (1.0 / MOTION_BLUR_GAMMA) * 255.0), 0.0, 255.0
        ).astype(np.uint8)
        output[top:bottom, :, 3] = np.clip(np.rint(alpha), 0.0, 255.0).astype(np.uint8)
    return output.tobytes()


__all__ = [
    "accumulate_linear_light",
    "accumulate_linear_light_np",
    "centered_shutter_samples",
    "interpolate_scene_frame",
    "shutter_sample_pairs",
]
