"""Design-mockup manifest reading: visibility windows, keyframes and motion deltas.

Stateless helpers only. Reveal and silhouette effects stay in
`capabilities_design_mockup.py` because they call the brush-reveal utility and
own the per-instance caches, and AES201 forbids a utility from importing
another utility.
"""

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Final

from modules.shared.src.taxonomy_compositor_vo import (
    CanvasMapping,
    SceneLayer,
    SceneLayerKind,
    Vector3,
    animation_type_of,
    as_float,
    select_keyframe_at_frame,
    validate_visible_range,
)


def manifest_visible_range(manifest_layer: Mapping[str, object]) -> tuple[int, int]:
    """Read and validate the manifest layer's visible frame window."""
    validated = validate_visible_range(manifest_layer.get("visible_range", [0, 0]))
    if validated is None:
        raise ValueError("Manifest layer visible_range must contain two values")
    return validated


def is_visible_at(
    manifest_layer: Mapping[str, object],
    start_frame: int,
    end_frame: int,
    frame_index: int,
) -> bool:
    """Decide visibility using the hold-after-animation policy."""
    hold_after_animation = manifest_layer.get("hold_after_animation", True)
    if not isinstance(hold_after_animation, bool):
        raise TypeError("Manifest hold_after_animation must be boolean")
    if hold_after_animation:
        return frame_index >= start_frame
    return start_frame <= frame_index <= end_frame


def validated_motion_keyframes(
    animator_layer: Mapping[str, object],
) -> Sequence[object]:
    """Return the validated motion keyframe sequence for one animator layer."""
    raw_keyframes = animator_layer.get("motion_keyframes", [])
    if not isinstance(raw_keyframes, Sequence) or isinstance(
        raw_keyframes, (str, bytes)
    ):
        raise TypeError("Animator motion_keyframes must be a sequence")
    return raw_keyframes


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
    """Validate one animator layer's motion keyframes once, eagerly.

    Raises the same ``TypeError`` the per-frame path raised — a non-sequence
    ``motion_keyframes`` or a non-mapping keyframe — but at scene preparation
    instead of on the first frame that samples it.
    """
    raw_keyframes = validated_motion_keyframes(animator_layer)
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
    """Select the latest indexed keyframe at or before a frame.

    Ordered sequences (everything the Animator emits) select by bisect in
    O(log K). A malformed, unsorted sequence keeps the legacy
    ``select_keyframe_at_frame`` prefix-scan semantics — behaviour for
    malformed data may not move with this optimisation.
    """
    if not index.keyframes:
        return None
    if not index.ordered:
        return select_keyframe_at_frame(index.keyframes, frame_index)
    position = bisect_right(index.frames, frame_index)
    if position == 0:
        return None
    return index.keyframes[position - 1]


def keyframe_at(
    animator_layer: Mapping[str, object], frame_index: int
) -> Mapping[str, object] | None:
    """Select the latest animator keyframe at or before a frame.

    Convenience wrapper that validates on every call; frame composition goes
    through :func:`validated_motion_keyframe_index` plus
    :func:`keyframe_from_index` so a scene pays the validation once.
    """
    return keyframe_from_index(
        validated_motion_keyframe_index(animator_layer), frame_index
    )


def animator_delta(
    manifest_layer: Mapping[str, object],
    keyframe: Mapping[str, object],
    mapping: CanvasMapping,
) -> tuple[float, float]:
    """Return the motion displacement via the shared Canvas Mapping contract.

    PRD 2.4 (coordinate ownership): the px->scene formula lives solely on
    CanvasMapping.animator_keyframe_delta; this function must not
    re-derive it (the drag-only gate lives there too).
    """
    return mapping.animator_keyframe_delta(keyframe, manifest_layer)


def keyframed_motion(
    layer: SceneLayer,
    manifest_layer: Mapping[str, object],
    keyframe: Mapping[str, object] | None,
    mapping: CanvasMapping,
) -> tuple[Vector3, float]:
    """Offset a plane by its drag keyframe and adopt the keyframe opacity."""
    position = layer.transform.position
    opacity = layer.opacity
    if keyframe is None:
        return position, opacity
    delta_x, delta_y = animator_delta(manifest_layer, keyframe, mapping)
    raw_opacity = keyframe.get("opacity", opacity)
    if isinstance(raw_opacity, (int, float)):
        opacity = float(raw_opacity)
    return (
        Vector3(position.x + delta_x, position.y - delta_y, position.z),
        opacity,
    )


def plane_destination(
    bounds: tuple[int, int, int, int],
    scene_origin: tuple[int, int],
    keyframe: Mapping[str, object] | None,
    manifest_layer: Mapping[str, object],
    mapping: CanvasMapping,
) -> tuple[int, int]:
    """Place the layer's native top-left inside the scene with motion applied."""
    delta_x, delta_y = (
        animator_delta(manifest_layer, keyframe, mapping) if keyframe else (0.0, 0.0)
    )
    origin_x, origin_y = scene_origin
    return (
        int(bounds[0] - origin_x + delta_x),
        int(bounds[1] - origin_y + delta_y),
    )


def scene_layer_kind(
    manifest_layer: Mapping[str, object], z_index: int
) -> SceneLayerKind:
    """Classify a plane as mockup, canvas, or design artwork."""
    if z_index == 0 or animation_type_of(manifest_layer) == "none":
        return SceneLayerKind.MOCKUP if z_index == 0 else SceneLayerKind.CANVAS
    return SceneLayerKind.DESIGN


__all__ = [
    "EMPTY_KEYFRAME_INDEX",
    "MotionKeyframeIndex",
    "animator_delta",
    "is_visible_at",
    "keyframe_at",
    "keyframe_from_index",
    "keyframed_motion",
    "manifest_visible_range",
    "plane_destination",
    "scene_layer_kind",
    "validated_motion_keyframe_index",
    "validated_motion_keyframes",
]
