"""Tests for camera-relative temporal motion blur."""

import numpy as np

from modules.renderer.src.utility_camera_relative_motion_blur import (
    camera_relative_motion_blur,
)


def _rgba(values: list[list[tuple[int, int, int, int]]]) -> bytes:
    return np.asarray(values, dtype=np.uint8).tobytes()


def test_first_frame_remains_unmodified() -> None:
    current = _rgba([[(20, 30, 40, 255), (80, 90, 100, 255)]])
    assert camera_relative_motion_blur(current, None, 2, 1) == current


def test_camera_matched_pixels_remain_byte_identical() -> None:
    """An object stationary on sensor stays sharp regardless of world speed."""
    frame = _rgba([[(10, 20, 30, 255), (200, 180, 160, 255)]])
    assert camera_relative_motion_blur(frame, frame, 2, 1) == frame


def test_relative_screen_motion_receives_linear_light_history() -> None:
    previous = _rgba([[(255, 255, 255, 255)]])
    current = _rgba([[(0, 0, 0, 255)]])
    result = np.frombuffer(
        camera_relative_motion_blur(current, previous, 1, 1), dtype=np.uint8
    ).reshape(1, 1, 4)

    assert 0 < result[0, 0, 0] < 255
    assert result[0, 0, 0] == result[0, 0, 1] == result[0, 0, 2]
    assert result[0, 0, 3] == 255


def test_current_occlusion_alpha_is_not_revived_from_history() -> None:
    previous = _rgba([[(255, 0, 0, 255)]])
    current = _rgba([[(0, 0, 0, 0)]])
    result = np.frombuffer(
        camera_relative_motion_blur(current, previous, 1, 1), dtype=np.uint8
    ).reshape(1, 1, 4)
    assert result[0, 0, 3] == 0
