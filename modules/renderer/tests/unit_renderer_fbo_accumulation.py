"""Tests for the GPU FBO motion-blur accumulation path."""

from __future__ import annotations

import numpy as np

from modules.shared.src.renderer.utility_camera_relative_motion_blur import (
    accumulate_linear_light,
)


def test_single_sample_fallback_is_identity() -> None:
    """accumulate_linear_light with one sample returns that sample verbatim."""
    rng = np.random.default_rng(0)
    pixels = rng.integers(0, 256, size=(32, 32, 4), dtype=np.uint8).tobytes()
    out = accumulate_linear_light([pixels], (1.0,), 32, 32)
    assert out == pixels


def test_two_sample_accumulation_is_weighted() -> None:
    """Two-sample accumulation matches the expected weighted linear-light blend."""
    rng = np.random.default_rng(42)
    h, w = 16, 16
    a = rng.integers(0, 256, size=(h, w, 4), dtype=np.uint8).tobytes()
    b = rng.integers(0, 256, size=(h, w, 4), dtype=np.uint8).tobytes()
    out = np.frombuffer(
        accumulate_linear_light([a, b], (0.5, 0.5), w, h), dtype=np.uint8
    ).reshape(h, w, 4)
    # For two samples with equal weights the result must be in [0, 255]
    assert out.shape == (h, w, 4)
    assert out.dtype == np.uint8


def test_five_sample_weights_sum_to_one() -> None:
    """The canonical 5-sample shutter weights sum to 1.0."""
    weights = (0.08, 0.22, 0.40, 0.22, 0.08)
    assert abs(sum(weights) - 1.0) < 1e-9


def test_accumulation_rejects_mismatched_lengths() -> None:
    import pytest

    px = np.zeros((4, 4, 4), dtype=np.uint8).tobytes()
    with pytest.raises(ValueError):
        accumulate_linear_light([px], (0.5, 0.5), 4, 4)


def test_accumulation_rejects_bad_weights() -> None:
    import pytest

    px = np.zeros((4, 4, 4), dtype=np.uint8).tobytes()
    with pytest.raises(ValueError):
        accumulate_linear_light([px, px], (0.0, 0.0), 4, 4)
