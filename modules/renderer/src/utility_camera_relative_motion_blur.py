"""Camera-relative, linear-light temporal accumulation for rendered frames."""

import numpy as np

from modules.shared.src.renderer.taxonomy_renderer_constant import (
    MOTION_BLUR_CHUNK_ROWS,
    MOTION_BLUR_DIFFERENCE_CEILING,
    MOTION_BLUR_DIFFERENCE_FLOOR,
    MOTION_BLUR_GAMMA,
    MOTION_BLUR_MAX_HISTORY_WEIGHT,
)

_LINEAR_LUT = (np.arange(256, dtype=np.float32) / 255.0) ** MOTION_BLUR_GAMMA


def camera_relative_motion_blur(
    current: bytes,
    previous: bytes | None,
    width: int,
    height: int,
) -> bytes:
    """Accumulate one trailing shutter sample using projected pixel movement.

    Both inputs are complete depth-resolved scene renders. Pixels that retain
    the same screen position relative to the camera are byte-identical and keep
    zero history weight; only changing projected pixels receive a linear-light
    trail. This naturally keeps an object sharp when camera and object move
    together, while world-fixed planes blur under a moving camera.
    """
    if previous is None or len(previous) != len(current):
        return current
    expected = width * height * 4
    if len(current) != expected:
        raise ValueError("motion-blur input must contain width*height*4 RGBA bytes")

    current_view = np.frombuffer(current, dtype=np.uint8).reshape(height, width, 4)
    previous_view = np.frombuffer(previous, dtype=np.uint8).reshape(height, width, 4)
    output = np.empty_like(current_view)
    span = max(
        1.0,
        MOTION_BLUR_DIFFERENCE_CEILING - MOTION_BLUR_DIFFERENCE_FLOOR,
    )

    for top in range(0, height, MOTION_BLUR_CHUNK_ROWS):
        bottom = min(height, top + MOTION_BLUR_CHUNK_ROWS)
        curr = current_view[top:bottom]
        prev = previous_view[top:bottom]
        difference = np.mean(
            np.abs(curr[..., :3].astype(np.int16) - prev[..., :3].astype(np.int16)),
            axis=2,
            dtype=np.float32,
        )
        motion = np.clip(
            (difference - MOTION_BLUR_DIFFERENCE_FLOOR) / span,
            0.0,
            1.0,
        )
        history_weight = motion[..., None] * MOTION_BLUR_MAX_HISTORY_WEIGHT

        current_linear = _LINEAR_LUT[curr[..., :3]]
        previous_linear = _LINEAR_LUT[prev[..., :3]]
        mixed_linear = (
            current_linear * (1.0 - history_weight)
            + previous_linear * history_weight
        )
        output[top:bottom, :, :3] = np.clip(
            np.rint(mixed_linear ** (1.0 / MOTION_BLUR_GAMMA) * 255.0),
            0.0,
            255.0,
        ).astype(np.uint8)
        # The encoded scene is opaque, but retaining current alpha prevents a
        # temporal sample from reviving pixels hidden by the current depth pass.
        output[top:bottom, :, 3] = curr[..., 3]

    return output.tobytes()


__all__ = ["camera_relative_motion_blur"]
