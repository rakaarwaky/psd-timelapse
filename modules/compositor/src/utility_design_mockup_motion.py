"""Design-mockup manifest reading: visibility windows, keyframes and motion deltas.

Stateless helpers only. Reveal and silhouette effects stay in
`capabilities_design_mockup.py` because they call the brush-reveal utility and
own the per-instance caches, and AES201 forbids a utility from importing
another utility.
"""

from collections.abc import Mapping, Sequence

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    animation_type_of,
    validate_visible_range,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    ANIMATED_TEXTURE_TYPES,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    keyframe_from_index,
    validated_motion_keyframe_index,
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


def shot_boundary_frames(
    manifest_layers: Sequence[Mapping[str, object]],
) -> list[int]:
    """Return the frames where an animated shot's artwork first appears.

    A shot boundary is ``visible_range.start`` (with ``start > 0``) of any
    layer that carries a brush or drag animation.  These are the frames the
    shot-transition crossfade centres on: the previous shot's artwork is gone
    and the new shot's light artwork has just landed, so the document-canvas
    and persistent background planes dip to a near-zero opacity over a few
    frames on either side, turning the hard 1-frame pop into a soft
    crossfade-to-dark.
    """
    boundaries: list[int] = []
    for manifest_layer in manifest_layers:
        if animation_type_of(manifest_layer) not in ANIMATED_TEXTURE_TYPES:
            continue
        start, _end = manifest_visible_range(manifest_layer)
        if start > 0:
            boundaries.append(start)
    return boundaries


def scene_layer_kind(
    manifest_layer: Mapping[str, object], z_index: int
) -> SceneLayerKind:
    """Classify a plane as mockup, canvas, or design artwork.

    Animated layers (brush/drag) snap to the base plane's depth (see
    ``CapabilitiesDesignMockup._plane_z_index``) but retain DESIGN kind so
    the reveal/clipping pipeline treats them as design planes. The animated
    check comes first because the snapped z_index no longer reflects their
    original manifest depth.
    """
    if animation_type_of(manifest_layer) in ("brush", "drag"):
        return SceneLayerKind.DESIGN
    if z_index == 0:
        return SceneLayerKind.MOCKUP
    return SceneLayerKind.CANVAS


__all__ = [
    "animator_delta",
    "is_visible_at",
    "keyframe_at",
    "keyframed_motion",
    "manifest_visible_range",
    "plane_destination",
    "scene_layer_kind",
    "validated_motion_keyframes",
]
