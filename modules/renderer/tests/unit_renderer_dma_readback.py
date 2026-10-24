"""Tests for the numpy direct-readback path and byte-identity vs the bytes path."""

from __future__ import annotations

import numpy as np

from modules.shared.src.renderer.utility_camera_relative_motion_blur import (
    accumulate_linear_light,
    accumulate_linear_light_np,
)
from modules.shared.src.renderer.utility_gpu_rasterizer import (
    _read_frame_to_numpy,  # noqa: F401  (import check)
)


def test_accumulate_np_single_sample_matches_bytes() -> None:
    """A single sample returns the input bytes verbatim in both paths."""
    rng = np.random.default_rng(42)
    pixels = rng.integers(0, 256, size=(64, 48, 4), dtype=np.uint8).tobytes()
    assert (
        accumulate_linear_light_np(
            [np.frombuffer(pixels, dtype=np.uint8).reshape(48, 64, 4)], (1.0,)
        )
        == pixels
    )


def test_accumulate_np_two_sample_matches_bytes() -> None:
    """Weighted blend of two samples produces identical bytes in both paths."""
    rng = np.random.default_rng(7)
    h, w = 32, 32
    a = rng.integers(0, 256, size=(h, w, 4), dtype=np.uint8)
    b = rng.integers(0, 256, size=(h, w, 4), dtype=np.uint8)

    result_np = np.frombuffer(
        accumulate_linear_light_np([a, b], (0.3, 0.7)),
        dtype=np.uint8,
    ).reshape(h, w, 4)
    result_bytes = np.frombuffer(
        accumulate_linear_light([a.tobytes(), b.tobytes()], (0.3, 0.7), w, h),
        dtype=np.uint8,
    ).reshape(h, w, 4)
    assert np.array_equal(result_np, result_bytes)


def test_accumulate_np_five_sample_matches_bytes() -> None:
    """Five-sample weighted accumulation matches the reference bytes path."""
    rng = np.random.default_rng(99)
    h, w = 24, 24
    samples = [rng.integers(0, 256, size=(h, w, 4), dtype=np.uint8) for _ in range(5)]
    weights = (0.08, 0.22, 0.40, 0.22, 0.08)

    result_np = np.frombuffer(
        accumulate_linear_light_np(samples, weights),
        dtype=np.uint8,
    ).reshape(h, w, 4)
    result_bytes = np.frombuffer(
        accumulate_linear_light([s.tobytes() for s in samples], weights, w, h),
        dtype=np.uint8,
    ).reshape(h, w, 4)
    assert np.array_equal(result_np, result_bytes)


def test_accumulate_np_rejects_mismatched_lengths() -> None:
    import pytest

    arr = np.zeros((4, 4, 4), dtype=np.uint8)
    with pytest.raises(ValueError):
        accumulate_linear_light_np([arr], (0.5, 0.5))
    with pytest.raises(ValueError):
        accumulate_linear_light_np([arr, arr], ())


def test_accumulate_np_rejects_nonpositive_weights_multi_sample() -> None:
    import pytest

    arr = np.zeros((4, 4, 4), dtype=np.uint8)
    with pytest.raises(ValueError):
        accumulate_linear_light_np([arr, arr], (0.0, 0.0))
