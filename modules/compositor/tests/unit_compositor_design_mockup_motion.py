"""Unit tests for validated motion-keyframe indexing.

The frame path samples each layer's motion keyframes through an index that is
validated once per scene and selected by bisect per frame; these tests pin the
selection semantics against the legacy ``select_keyframe_at_frame`` scan —
empty sequences, boundaries, duplicate frames, malformed (non-mapping) entries
and unsorted input may not drift with the optimisation.
"""

from __future__ import annotations

import pytest

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    select_keyframe_at_frame,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    EMPTY_KEYFRAME_INDEX,
    keyframe_from_index,
    validated_motion_keyframe_index,
)
from modules.compositor.src.utility_design_mockup_motion import (
    keyframe_at,
)


def _layer(*frames: int) -> dict[str, object]:
    return {"motion_keyframes": [{"frame": frame} for frame in frames]}


def test_empty_sequence_and_empty_index_select_none() -> None:
    index = validated_motion_keyframe_index({"motion_keyframes": []})

    assert keyframe_from_index(index, 0) is None
    assert keyframe_from_index(EMPTY_KEYFRAME_INDEX, 99) is None
    assert keyframe_at({"motion_keyframes": []}, 99) is None


def test_missing_motion_keyframes_default_to_empty() -> None:
    index = validated_motion_keyframe_index({})

    assert index.keyframes == ()
    assert keyframe_from_index(index, 10) is None


@pytest.mark.parametrize(
    "frames,probe",
    [
        # Before the first keyframe: nothing at or before the frame yet.
        ((10, 20, 30), 9),
        # Exactly on a keyframe, between keyframes, and past the last one.
        ((10, 20, 30), 10),
        ((10, 20, 30), 25),
        ((10, 20, 30), 300),
        # Duplicate frame numbers: the LAST of the equals wins, as the scan did.
        ((10, 20, 20, 30), 20),
        # A non-numeric frame counts as 0, exactly as int(as_float(...)) did.
        ((0, 5), 3),
    ],
)
def test_index_selection_matches_the_legacy_scan(
    frames: tuple[int, ...], probe: int
) -> None:
    layer = _layer(*frames)
    index = validated_motion_keyframe_index(layer)

    assert index.ordered is True
    assert keyframe_from_index(index, probe) == select_keyframe_at_frame(
        layer["motion_keyframes"], probe
    )


def test_every_frame_of_an_ordered_sequence_matches_the_scan() -> None:
    layer = _layer(*range(0, 500, 7))
    index = validated_motion_keyframe_index(layer)

    for frame in range(-3, 510):
        assert keyframe_from_index(index, frame) == select_keyframe_at_frame(
            layer["motion_keyframes"], frame
        )


def test_unsorted_sequence_keeps_the_legacy_prefix_scan_semantics() -> None:
    """Malformed (unsorted) input must not be reinterpreted as sorted data.

    The bisect path is gated on ``ordered``; an unsorted sequence falls back
    to the historical scan, which stops at the first keyframe beyond the
    frame — a full sort-based lookup would answer differently here.
    """
    layer = {"motion_keyframes": [{"frame": 10}, {"frame": 5}]}
    index = validated_motion_keyframe_index(layer)

    assert index.ordered is False
    assert keyframe_from_index(index, 7) is select_keyframe_at_frame(
        layer["motion_keyframes"], 7
    )
    assert keyframe_from_index(index, 12) is select_keyframe_at_frame(
        layer["motion_keyframes"], 12
    )


def test_non_mapping_keyframe_raises_during_index_build() -> None:
    with pytest.raises(TypeError, match="keyframe must be a mapping"):
        validated_motion_keyframe_index(
            {"motion_keyframes": [{"frame": 0}, "not-a-mapping"]}
        )


def test_non_sequence_motion_keyframes_raises_during_index_build() -> None:
    with pytest.raises(TypeError, match="motion_keyframes must be a sequence"):
        validated_motion_keyframe_index({"motion_keyframes": "nope"})


def test_keyframe_at_still_validates_and_selects_standalone() -> None:
    """The convenience wrapper keeps the per-call contract for one-shot callers."""
    layer = _layer(10, 20, 30)

    assert keyframe_at(layer, 19)["frame"] == 10
    assert keyframe_at(layer, 20)["frame"] == 20
    assert keyframe_at(layer, 5) is None


def test_index_is_immutable_snapshot_of_the_layer() -> None:
    """The index freezes the sequence it validated; later mutation is not read."""
    keyframes: list[object] = [{"frame": 10}]
    layer = {"motion_keyframes": keyframes}
    index = validated_motion_keyframe_index(layer)

    keyframes.append({"frame": 99})

    assert keyframe_from_index(index, 50)["frame"] == 10
