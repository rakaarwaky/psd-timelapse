"""Tests for camera-relative temporal supersampling."""

import numpy as np

from modules.renderer.src.utility_camera_relative_motion_blur import (
    accumulate_linear_light,
    interpolate_scene_frame,
    shutter_scene_samples,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)


def _frame(index: int, object_x: float, camera_x: float) -> SceneFrame:
    layer = SceneLayer(
        layer_id="object",
        name="Object",
        kind=SceneLayerKind.DESIGN,
        texture_path="object.png",
        transform=SceneTransform(position=Vector3(object_x, 0.0, 0.0)),
    )
    return SceneFrame(
        layers=(layer,),
        camera=CameraState(
            position=Vector3(camera_x, 0.0, 1800.0),
            target=Vector3(camera_x, 0.0, 0.0),
        ),
        output_size=(2, 1),
        frame_index=index,
    )


def test_first_frame_has_one_unmodified_shutter_sample() -> None:
    current = _frame(0, 0.0, 0.0)
    assert shutter_scene_samples(None, current) == (current,)


def test_visibility_change_disables_shutter_interpolation() -> None:
    previous = _frame(0, 0.0, 0.0)
    current = _frame(1, 100.0, 0.0)
    hidden = previous.layers[0]
    previous = SceneFrame(
        layers=(
            SceneLayer(
                layer_id=hidden.layer_id,
                name=hidden.name,
                kind=hidden.kind,
                texture_path=hidden.texture_path,
                transform=hidden.transform,
                visible=False,
            ),
        ),
        camera=previous.camera,
        output_size=previous.output_size,
        frame_index=previous.frame_index,
    )

    assert shutter_scene_samples(previous, current) == (current,)


def test_subframe_interpolates_object_and_camera_together() -> None:
    previous = _frame(0, 0.0, 0.0)
    current = _frame(1, 100.0, 100.0)
    midpoint = interpolate_scene_frame(previous, current, 0.5)

    assert midpoint.layers[0].transform.position.x == 50.0
    assert midpoint.camera.position.x == 50.0
    assert midpoint.camera.target.x == 50.0


def test_shutter_samples_trace_continuous_geometry_not_old_frame_ghosts() -> None:
    samples = shutter_scene_samples(_frame(0, 0.0, 0.0), _frame(1, 100.0, 0.0))
    positions = [sample.layers[0].transform.position.x for sample in samples]
    assert positions == [60.0, 80.0, 100.0]


def test_linear_light_accumulation_is_brighter_than_srgb_average() -> None:
    black = np.array([[[0, 0, 0, 255]]], dtype=np.uint8).tobytes()
    white = np.array([[[255, 255, 255, 255]]], dtype=np.uint8).tobytes()
    result = np.frombuffer(
        accumulate_linear_light((black, white), 1, 1), dtype=np.uint8
    ).reshape(1, 1, 4)

    assert 127 < result[0, 0, 0] < 255
    assert result[0, 0, 3] == 255
