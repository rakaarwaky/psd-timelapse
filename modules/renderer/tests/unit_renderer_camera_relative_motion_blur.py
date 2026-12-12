"""Tests for adaptive camera-relative temporal supersampling."""

import numpy as np

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.renderer.src.utility_camera_relative_motion_blur import (
    accumulate_linear_light,
    centered_shutter_samples,
    interpolate_scene_frame,
)


def _frame(
    index: int, object_x: float, camera_x: float, *, visible: bool = True
) -> SceneFrame:
    layer = SceneLayer(
        layer_id="object",
        name="Object",
        kind=SceneLayerKind.DESIGN,
        texture_path="object.png",
        transform=SceneTransform(position=Vector3(object_x, 0.0, 0.0)),
        visible=visible,
    )
    return SceneFrame(
        layers=(layer,),
        camera=CameraState(
            position=Vector3(camera_x, 0.0, 1800.0),
            target=Vector3(camera_x, 0.0, 0.0),
        ),
        output_size=(1080, 1920),
        frame_index=index,
    )


def test_boundary_frame_has_one_unmodified_sample() -> None:
    current = _frame(0, 0.0, 0.0)
    samples, weights = centered_shutter_samples(None, current, _frame(1, 10.0, 0.0))
    assert samples == (current,)
    assert weights == (1.0,)


def test_camera_matched_motion_stays_single_sample() -> None:
    """Equal projected motion means no blur even at high world velocity."""
    samples, weights = centered_shutter_samples(
        _frame(0, 0.0, 0.0),
        _frame(1, 100.0, 100.0),
        _frame(2, 200.0, 200.0),
    )
    assert len(samples) == 1
    assert weights == (1.0,)


def test_fast_relative_motion_uses_three_centered_weighted_samples() -> None:
    samples, weights = centered_shutter_samples(
        _frame(0, 0.0, 0.0),
        _frame(1, 100.0, 0.0),
        _frame(2, 200.0, 0.0),
    )
    positions = [sample.layers[0].transform.position.x for sample in samples]
    assert positions == [85.0, 100.0, 115.0]
    assert weights == (0.15, 0.70, 0.15)


def test_visibility_cut_disables_temporal_sampling() -> None:
    current = _frame(1, 100.0, 0.0)
    samples, _ = centered_shutter_samples(
        _frame(0, 0.0, 0.0, visible=False),
        current,
        _frame(2, 200.0, 0.0),
    )
    assert samples == (current,)


def test_subframe_interpolates_object_and_camera_together() -> None:
    midpoint = interpolate_scene_frame(
        _frame(0, 0.0, 0.0), _frame(1, 100.0, 100.0), 0.5
    )
    assert midpoint.layers[0].transform.position.x == 50.0
    assert midpoint.camera.position.x == 50.0
    assert midpoint.camera.target.x == 50.0


def test_static_layer_keeps_end_opacity_under_temporal_blend() -> None:
    """A layer whose transform is unchanged is not smeared by the shutter.

    The compositor emits per-frame opacity dips for the persistent
    background layer (bg-fade). Those dips live on a layer whose transform
    never changes between shutter samples, so the temporal blend must take
    the end-frame opacity verbatim instead of mixing it with the start
    frame. Otherwise the dip gets diluted and the glitch returns.
    """
    start = SceneFrame(
        layers=(
            SceneLayer(
                layer_id="bg",
                name="bg",
                kind=SceneLayerKind.CANVAS,
                texture_path="bg.png",
                transform=SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
                opacity=1.0,
            ),
        ),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 1800.0),
            target=Vector3(0.0, 0.0, 0.0),
        ),
        output_size=(1080, 1920),
        frame_index=35,
    )
    end = SceneFrame(
        layers=(
            SceneLayer(
                layer_id="bg",
                name="bg",
                kind=SceneLayerKind.CANVAS,
                texture_path="bg.png",
                transform=SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
                opacity=0.05,  # bg-fade dip at the boundary frame
            ),
        ),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 1800.0),
            target=Vector3(0.0, 0.0, 0.0),
        ),
        output_size=(1080, 1920),
        frame_index=36,
    )
    mid = interpolate_scene_frame(start, end, 0.5)
    assert mid.layers[0].opacity == 0.05
    # The moving artwork layer DOES interpolate opacity.
    moving_start = SceneFrame(
        layers=(
            SceneLayer(
                layer_id="art",
                name="art",
                kind=SceneLayerKind.DESIGN,
                texture_path="art.png",
                transform=SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
                opacity=1.0,
            ),
        ),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 1800.0),
            target=Vector3(0.0, 0.0, 0.0),
        ),
        output_size=(1080, 1920),
        frame_index=35,
    )
    moving_end = SceneFrame(
        layers=(
            SceneLayer(
                layer_id="art",
                name="art",
                kind=SceneLayerKind.DESIGN,
                texture_path="art.png",
                transform=SceneTransform(position=Vector3(100.0, 0.0, 0.0)),
                opacity=0.25,
            ),
        ),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 1800.0),
            target=Vector3(0.0, 0.0, 0.0),
        ),
        output_size=(1080, 1920),
        frame_index=36,
    )
    mid_moving = interpolate_scene_frame(moving_start, moving_end, 0.5)
    assert mid_moving.layers[0].opacity == 0.625


def test_weighted_linear_light_is_brighter_than_srgb_average() -> None:
    black = np.array([[[0, 0, 0, 255]]], dtype=np.uint8).tobytes()
    white = np.array([[[255, 255, 255, 255]]], dtype=np.uint8).tobytes()
    result = np.frombuffer(
        accumulate_linear_light((black, white), (0.5, 0.5), 1, 1),
        dtype=np.uint8,
    ).reshape(1, 1, 4)
    assert 127 < result[0, 0, 0] < 255
    assert result[0, 0, 3] == 255
