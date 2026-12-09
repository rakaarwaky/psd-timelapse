"""Value objects describing Design Mockup frame rendering requests."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Final

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    select_keyframe_at_frame,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneLayer,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    ScreenSpaceTransform,
    as_float,
)

LayerImageMap = Mapping[str, tuple[tuple[int, int, int, int], object]]


@dataclass(frozen=True)
class MotionKeyframeIndex:
    """One layer's validated motion keyframes with pre-extracted frame numbers.

    The capability validates each immutable sequence once per scene instead of
    re-validating and re-scanning it for every layer and every frame (the
    movement path and the reveal path each used to walk it again). ``frames``
    mirrors ``select_keyframe_at_frame``'s ``int(as_float(frame))`` reading so
    selection semantics — including non-numeric frames counting as 0 — are
    identical to the legacy scan; ``ordered`` records whether those frame
    numbers are non-decreasing.
    """

    keyframes: tuple[Mapping[str, object], ...] = ()
    frames: tuple[int, ...] = ()
    ordered: bool = True


EMPTY_KEYFRAME_INDEX: Final = MotionKeyframeIndex()


def validated_motion_keyframe_index(
    animator_layer: Mapping[str, object],
) -> MotionKeyframeIndex:
    """Validate one animator layer's motion keyframes once, eagerly."""
    raw_keyframes = animator_layer.get("motion_keyframes", [])
    if not isinstance(raw_keyframes, Sequence) or isinstance(
        raw_keyframes, (str, bytes)
    ):
        raise TypeError("Animator motion_keyframes must be a sequence")
    keyframes: list[Mapping[str, object]] = []
    frames: list[int] = []
    for raw_keyframe in raw_keyframes:
        if not isinstance(raw_keyframe, Mapping):
            raise TypeError("Animator keyframe must be a mapping")
        keyframes.append(raw_keyframe)
        frames.append(int(as_float(raw_keyframe.get("frame"), 0.0)))
    ordered = all(earlier <= later for earlier, later in pairwise(frames))
    return MotionKeyframeIndex(tuple(keyframes), tuple(frames), ordered)


def keyframe_from_index(
    index: MotionKeyframeIndex, frame_index: int
) -> Mapping[str, object] | None:
    """Select the latest indexed keyframe at or before a frame."""
    if not index.keyframes:
        return None
    if not index.ordered:
        return select_keyframe_at_frame(index.keyframes, frame_index)
    position = bisect_right(index.frames, frame_index)
    if position == 0:
        return None
    return index.keyframes[position - 1]


@dataclass(frozen=True)
class DesignMockupFrameRequest:
    """Immutable input bundle required to render one Design Mockup frame."""

    base_layers: Sequence[SceneLayer]
    layer_images: LayerImageMap
    manifest_layers: Sequence[Mapping[str, object]]
    animator_layers: Mapping[str, object]
    frame_index: int
    canvas_size: tuple[int, int]
    texture_dir: Path
    scene_origin: tuple[int, int]
    screen_transform: ScreenSpaceTransform
    camera_state: CameraState
    output_size: tuple[int, int]
    mapping: CanvasMapping


__all__ = [
    "EMPTY_KEYFRAME_INDEX",
    "DesignMockupFrameRequest",
    "LayerImageMap",
    "MotionKeyframeIndex",
    "keyframe_from_index",
    "validated_motion_keyframe_index",
]
