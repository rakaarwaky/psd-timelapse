"""Regression locks for adaptive camera-relative motion blur.

These cases protect the failures found during visual QA: ghost trails from old
frame blending, blur on camera-matched objects, pre-echo when a layer appears,
and trailing-only exposure that shifted the perceived object position.
"""

import pytest

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.renderer.src.utility_camera_relative_motion_blur import (
    centered_shutter_samples,
)


def _frame(
    index: int,
    object_x: float,
    camera_x: float,
    *,
    visible: bool = True,
) -> SceneFrame:
    return SceneFrame(
        layers=(
            SceneLayer(
                layer_id="design-center",
                name="Design Center",
                kind=SceneLayerKind.DESIGN,
                texture_path=f"design-{index}.png",
                transform=SceneTransform(position=Vector3(object_x, 0.0, 0.0)),
                visible=visible,
            ),
        ),
        camera=CameraState(
            position=Vector3(camera_x, 0.0, 1800.0),
            target=Vector3(camera_x, 0.0, 0.0),
        ),
        output_size=(1080, 1920),
        frame_index=index,
    )


def test_regression_equal_object_and_camera_motion_stays_sharp() -> None:
    """Two equal-velocity bodies have zero relative sensor motion."""
    current = _frame(1, 120.0, 120.0)
    samples, weights = centered_shutter_samples(
        _frame(0, 0.0, 0.0),
        current,
        _frame(2, 240.0, 240.0),
    )
    assert samples == (current,)
    assert weights == (1.0,)


def test_regression_fast_blur_is_centered_on_current_pose() -> None:
    """A symmetric high-velocity shutter centers on the current pose."""
    samples, weights = centered_shutter_samples(
        _frame(0, 0.0, 0.0),
        _frame(1, 100.0, 0.0),
        _frame(2, 200.0, 0.0),
    )
    positions = [sample.layers[0].transform.position.x for sample in samples]

    assert positions == pytest.approx([85.0, 100.0, 115.0])
    weighted_center = sum(
        weight * position for weight, position in zip(weights, positions)
    )
    assert weighted_center == pytest.approx(100.0)
    assert weights[1] == max(weights)


def test_regression_design_center_spawn_has_no_pre_echo() -> None:
    """A newly visible center design must not flash at an interpolated pose."""
    current = _frame(270, 100.0, 0.0, visible=True)
    samples, weights = centered_shutter_samples(
        _frame(269, 0.0, 0.0, visible=False),
        current,
        _frame(271, 110.0, 0.0, visible=True),
    )
    assert samples == (current,)
    assert weights == (1.0,)


def test_regression_disappearing_layer_has_no_post_echo() -> None:
    current = _frame(300, 100.0, 0.0, visible=True)
    samples, weights = centered_shutter_samples(
        _frame(299, 90.0, 0.0, visible=True),
        current,
        _frame(301, 110.0, 0.0, visible=False),
    )
    assert samples == (current,)
    assert weights == (1.0,)


def test_regression_keyframe_boundary_has_no_ghost() -> None:
    """A keyframe that holds its pose then starts moving is a boundary.

    The shutter window straddles a keyframe start: the layer is at rest
    35->36 but begins its reveal on 36->37. The asymmetric per-segment
    velocity must collapse to a single sample instead of blending the
    just-before pose in as a sharp white ghost.
    """
    current = _frame(36, 100.0, 0.0)
    samples, weights = centered_shutter_samples(
        _frame(35, 100.0, 0.0),
        current,
        _frame(37, 200.0, 0.0),
    )
    assert samples == (current,)
    assert weights == (1.0,)


def test_regression_uniform_pan_keeps_shutter() -> None:
    """Equal motion on both segments is a genuine pan, not a boundary."""
    current = _frame(60, 100.0, 0.0)
    samples, weights = centered_shutter_samples(
        _frame(59, 0.0, 0.0),
        current,
        _frame(61, 200.0, 0.0),
    )
    assert len(samples) > 1
    assert weights[1] == max(weights)
