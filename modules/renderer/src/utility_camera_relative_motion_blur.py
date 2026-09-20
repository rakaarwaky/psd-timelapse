"""Camera-relative temporal supersampling and linear-light accumulation."""

from collections.abc import Sequence

import numpy as np

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    Rotation3,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneTransform,
    Vector3,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    MOTION_BLUR_CHUNK_ROWS,
    MOTION_BLUR_GAMMA,
    MOTION_BLUR_SAMPLE_TIMES,
)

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
    previous: SceneFrame, current: SceneFrame, progress: float
) -> SceneFrame:
    """Build one true geometry/camera subframe inside the shutter interval."""
    clamped = min(max(progress, 0.0), 1.0)
    previous_layers = {layer.layer_id: layer for layer in previous.layers}
    layers: list[SceneLayer] = []
    for current_layer in current.layers:
        previous_layer = previous_layers.get(current_layer.layer_id)
        if previous_layer is None:
            layers.append(current_layer)
            continue
        layers.append(
            SceneLayer(
                layer_id=current_layer.layer_id,
                name=current_layer.name,
                kind=current_layer.kind,
                texture_path=current_layer.texture_path,
                transform=_transform(
                    previous_layer.transform,
                    current_layer.transform,
                    clamped,
                ),
                opacity=_mix(
                    previous_layer.opacity,
                    current_layer.opacity,
                    clamped,
                ),
                blend_mode=current_layer.blend_mode,
                mask_texture_path=current_layer.mask_texture_path,
                visible=current_layer.visible,
                # Current-frame pixels are sampled at multiple projected poses;
                # geometry and camera—not a faded old image—form the blur.
                image_data=current_layer.image_data,
            )
        )
    return SceneFrame(
        layers=tuple(layers),
        camera=_camera(previous.camera, current.camera, clamped),
        output_size=current.output_size,
        frame_index=current.frame_index,
    )


def _has_temporal_discontinuity(previous: SceneFrame, current: SceneFrame) -> bool:
    """Detect cuts/spawns that must never be smeared across the shutter."""
    previous_layers = {layer.layer_id: layer for layer in previous.layers}
    current_layers = {layer.layer_id: layer for layer in current.layers}
    if previous_layers.keys() != current_layers.keys():
        return True
    return any(
        previous_layers[layer_id].visible != current_layers[layer_id].visible
        for layer_id in current_layers
    )


def shutter_scene_samples(
    previous: SceneFrame | None, current: SceneFrame
) -> tuple[SceneFrame, ...]:
    """Return deterministic trailing-shutter samples, excluding visual cuts."""
    if (
        previous is None
        or previous.output_size != current.output_size
        or _has_temporal_discontinuity(previous, current)
    ):
        # A layer spawn/cut has no physically meaningful in-between pose. Using
        # the current layer at earlier shutter times creates the one-frame
        # pre-echo/teleport glitch seen at shot boundaries.
        return (current,)
    return tuple(
        interpolate_scene_frame(previous, current, progress)
        for progress in MOTION_BLUR_SAMPLE_TIMES
    )


def accumulate_linear_light(
    samples: Sequence[bytes], width: int, height: int
) -> bytes:
    """Average RGBA raster samples in linear light with bounded working memory."""
    if not samples:
        raise ValueError("motion blur requires at least one raster sample")
    expected = width * height * 4
    if any(len(sample) != expected for sample in samples):
        raise ValueError("motion-blur sample must contain width*height*4 RGBA bytes")
    if len(samples) == 1:
        return samples[0]

    views = [
        np.frombuffer(sample, dtype=np.uint8).reshape(height, width, 4)
        for sample in samples
    ]
    output = np.empty_like(views[-1])
    weight = 1.0 / len(views)
    for top in range(0, height, MOTION_BLUR_CHUNK_ROWS):
        bottom = min(height, top + MOTION_BLUR_CHUNK_ROWS)
        linear = np.zeros((bottom - top, width, 3), dtype=np.float32)
        alpha = np.zeros((bottom - top, width), dtype=np.float32)
        for view in views:
            linear += _LINEAR_LUT[view[top:bottom, :, :3]] * weight
            alpha += view[top:bottom, :, 3].astype(np.float32) * weight
        output[top:bottom, :, :3] = np.clip(
            np.rint(linear ** (1.0 / MOTION_BLUR_GAMMA) * 255.0),
            0.0,
            255.0,
        ).astype(np.uint8)
        output[top:bottom, :, 3] = np.clip(np.rint(alpha), 0.0, 255.0).astype(
            np.uint8
        )
    return output.tobytes()


__all__ = [
    "accumulate_linear_light",
    "interpolate_scene_frame",
    "shutter_scene_samples",
]
