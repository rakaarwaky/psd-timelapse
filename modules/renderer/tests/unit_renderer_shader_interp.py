"""Tests for shutter_sample_pairs and GPU interpolation helpers."""

from __future__ import annotations

import numpy as np

from modules.shared.src.renderer.utility_camera_relative_motion_blur import (
    shutter_sample_pairs,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    layer_model_matrix,
    lerp_model_matrix,
)


def _frame(index: int, x: float) -> SceneFrame:
    layer = SceneLayer(
        layer_id="obj",
        name="Obj",
        kind=SceneLayerKind.DESIGN,
        texture_path="t.png",
        transform=SceneTransform(position=Vector3(x, 0.0, 0.0)),
    )
    return SceneFrame(
        layers=(layer,),
        camera=CameraState(position=Vector3(x, 0.0, 1800.0)),
        output_size=(540, 960),
        frame_index=index,
    )


def test_pairs_one_sample_is_identity() -> None:
    cur = _frame(1, 0.0)
    pairs = shutter_sample_pairs(None, cur, None, 1)
    assert len(pairs) == 1
    a, b, p = pairs[0]
    assert a is cur and b is cur and p == 1.0


def test_pairs_three_samples() -> None:
    prev, cur, fol = _frame(0, 0.0), _frame(1, 100.0), _frame(2, 200.0)
    pairs = shutter_sample_pairs(prev, cur, fol, 3)
    assert len(pairs) == 3
    assert pairs[0] == (prev, cur, 0.85)
    assert pairs[1] == (cur, cur, 1.0)
    assert pairs[2] == (cur, fol, 0.15)


def test_pairs_five_samples() -> None:
    prev, cur, fol = _frame(0, 0.0), _frame(1, 100.0), _frame(2, 200.0)
    pairs = shutter_sample_pairs(prev, cur, fol, 5)
    assert len(pairs) == 5
    assert pairs[0] == (prev, cur, 0.80)
    assert pairs[1] == (prev, cur, 0.90)
    assert pairs[2] == (cur, cur, 1.0)
    assert pairs[3] == (cur, fol, 0.10)
    assert pairs[4] == (cur, fol, 0.20)


def test_pairs_rejects_unknown_count() -> None:
    cur = _frame(0, 0.0)
    import pytest

    with pytest.raises(ValueError):
        shutter_sample_pairs(None, cur, None, 2)


def test_lerp_model_matrix_at_zero_and_one() -> None:
    a = layer_model_matrix(_frame(0, 0.0).layers[0], 540, 960)
    b = layer_model_matrix(_frame(1, 100.0).layers[0], 540, 960)
    np.testing.assert_array_equal(lerp_model_matrix(a, b, 0.0), a)
    np.testing.assert_array_equal(lerp_model_matrix(a, b, 1.0), b)


def test_lerp_model_matrix_midpoint() -> None:
    a = layer_model_matrix(_frame(0, 0.0).layers[0], 540, 960)
    b = layer_model_matrix(_frame(1, 100.0).layers[0], 540, 960)
    mid = lerp_model_matrix(a, b, 0.5)
    expected_a = 0.5 * a + 0.5 * b
    np.testing.assert_array_equal(mid, expected_a.astype(np.float32))


def test_interp_frame_matches_pairs_for_single_sample() -> None:
    """At progress=1.0, lerp_model_matrix(a, a, 1.0) == a (identity)."""
    a = layer_model_matrix(_frame(0, 50.0).layers[0], 540, 960)
    np.testing.assert_array_equal(lerp_model_matrix(a, a, 1.0), a)
