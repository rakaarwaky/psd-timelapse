"""Shot-boundary opacity fade for persistent background layers.

A persistent background (``animation_type: none``, spanning the whole video)
sits behind animated artwork.  At each shot boundary — the frame where the
first artwork layer becomes visible — the background's UI-mockup texture is
the only visible content for one frame, producing a hard 1-frame pop.  This
utility generates a contiguous opacity-dip keyframe sequence that turns that
pop into a short crossfade.
"""

from typing import Final

from modules.animator.src.taxonomy_animator_constant import (
    ANIMATION_TYPE_BRUSH,
    ANIMATION_TYPE_DRAG,
    BG_FADE_OPACITY,
    BG_FADE_SPAN,
)
from modules.animator.src.taxonomy_animator_vo import MotionKeyframeVO
from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest

__all__ = ["generate_bg_fade_keyframes"]

_ANIMATED_TYPES: Final = (ANIMATION_TYPE_BRUSH, ANIMATION_TYPE_DRAG)


def generate_bg_fade_keyframes(
    manifest: ScriptingManifest,
    layer_id: str,
    full_start: int,
    full_end: int,
) -> list[MotionKeyframeVO]:
    """Return opacity-dip keyframes for a persistent background layer.

    Returns an empty list when the layer is not a persistent background
    (``full_start > 0`` or ``full_end < total_frames - 1``), when no animated
    shot-boundary frames exist, or when the layer has no animated siblings.
    """
    # A persistent background starts at frame 0 and extends to (or past) the
    # last frame of the video.  The visible_range end may be inclusive of the
    # last frame index or one past it, so accept both.
    persistent = full_start == 0 and full_end >= manifest.total_frames - 1
    if not persistent:
        return []

    boundaries: list[int] = []
    for other in manifest.layers:
        if other.id == layer_id:
            continue
        if other.animation_type in _ANIMATED_TYPES:
            start, _end = other.visible_range
            if start > 0:
                boundaries.append(start)

    if not boundaries:
        return []

    boundary_set = set(boundaries)
    keyframes: list[MotionKeyframeVO] = []
    for frame in range(full_start, full_end + 1):
        # Nearest boundary, considering both sides: the dip is symmetric
        # around the boundary so the boundary frame itself and the frames
        # just after it are the dark crossfade, not just the lead-in.
        nearest: int | None = None
        for b in boundary_set:
            if abs(frame - b) <= BG_FADE_SPAN and (
                nearest is None or abs(frame - b) < abs(frame - nearest)
            ):
                nearest = b
        if nearest is None:
            opacity = 1.0
        else:
            dist = abs(frame - nearest)
            # Linear ease: BG_FADE_OPACITY at the boundary frame (dist=0),
            # 1.0 at the span edge (dist=SPAN).
            frac = min(1.0, dist / BG_FADE_SPAN)
            opacity = BG_FADE_OPACITY + (1.0 - BG_FADE_OPACITY) * frac
        keyframes.append(MotionKeyframeVO(frame=frame, x=0, y=0, opacity=opacity))

    return keyframes
