"""Scene-scoped camera timeline: build once, sample every frame identically.

The camera sampler used to re-parse every manifest layer's animation type and
visible range per frame (and again during the intro recursion, and once more
inside the transition-weight helper). ``CameraTimeline`` moves that parse to
scene preparation; these tests pin that the parse is faithful and that sampling
with a prebuilt timeline is indistinguishable from building one per call —
including the intro, hold-gap, transition and outro branches.
"""

from __future__ import annotations

import pytest

from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraTimeline,
)
from modules.compositor.src.utility_camera_framing import (
    compute_frame_camera_state,
)

# Two shots with a shot-transition hold between them, an intro gap before the
# first, and the final shot closing the timeline (the outro pull-back branch).
_MANIFEST: list[dict[str, object]] = [
    {"id": "static", "name": "static", "animation_type": "none"},
    {
        "id": "brush",
        "name": "brush",
        "animation_type": "brush",
        "visible_range": [40, 120],
    },
    {
        "id": "drag",
        "name": "drag",
        "animation_type": "drag",
        "visible_range": [160, 260],
    },
]

_LAYER_IMAGES = {
    "static": ((0, 0, 400, 500), None),
    "brush": ((40, 60, 160, 220), None),
    "drag": ((160, 200, 300, 340), None),
}

_SCENE_SIZE = (400, 500)
_SCENE_ORIGIN = (0, 0)
_SCENE_SCALE = 0.6
_CAMERA_DISTANCE = 1800.0


def _sample(frame_index: int, timeline: CameraTimeline | None) -> object:
    return compute_frame_camera_state(
        _MANIFEST,
        _LAYER_IMAGES,
        {},
        frame_index,
        _SCENE_SIZE,
        _SCENE_ORIGIN,
        _SCENE_SCALE,
        _CAMERA_DISTANCE,
        ease=silk_ease,
        timeline=timeline,
    )


def test_timeline_parses_animated_ranges_and_final_action() -> None:
    timeline = CameraTimeline.from_manifest_layers(_MANIFEST)

    assert timeline.animated == ((1, 40, 120), (2, 160, 260))
    assert timeline.final_end_frame == 260
    assert timeline.final_layer_idx == 2
    assert timeline.final_layer_range == (160, 260)


def test_timeline_of_static_only_scene_is_empty() -> None:
    timeline = CameraTimeline.from_manifest_layers(
        [{"id": "only", "name": "only", "animation_type": "none"}]
    )

    assert timeline.animated == ()
    assert timeline.final_end_frame is None
    assert timeline.final_layer_range is None


def test_timeline_tolerates_missing_or_malformed_visible_ranges() -> None:
    timeline = CameraTimeline.from_manifest_layers(
        [
            {"id": "a", "name": "a", "animation_type": "drag"},  # no range
            {"id": "b", "name": "b", "animation_type": "brush", "visible_range": [1]},
        ]
    )

    # A malformed range degrades to the historical [0, 999999] default.
    assert timeline.animated == ((0, 0, 999999), (1, 0, 999999))
    assert timeline.final_end_frame == 999999
    assert timeline.final_layer_range is None  # layer 0's own range is malformed


def test_empty_manifest_builds_an_empty_timeline() -> None:
    timeline = CameraTimeline.from_manifest_layers([])

    assert timeline.animated == ()
    assert timeline.final_end_frame is None
    assert timeline.final_layer_idx == 0
    assert timeline.final_layer_range is None


@pytest.mark.parametrize(
    "frame_index",
    [
        0,  # before any animation: intro branch
        20,  # inside the intro still/zoom window
        40,  # first shot start (intro recursion target)
        100,  # mid brush shot
        140,  # shot-transition hold gap between shots
        200,  # mid drag shot
        255,  # outro lead-in
        300,  # outro settled
    ],
)
def test_sampling_with_a_prebuilt_timeline_matches_building_one(
    frame_index: int,
) -> None:
    timeline = CameraTimeline.from_manifest_layers(_MANIFEST)

    with_timeline = _sample(frame_index, timeline)
    fresh = _sample(frame_index, None)

    assert with_timeline == fresh


def test_the_same_timeline_object_can_be_reused_across_frames() -> None:
    timeline = CameraTimeline.from_manifest_layers(_MANIFEST)

    states = [_sample(frame, timeline) for frame in range(0, 320, 17)]

    assert len(states) == 19
    assert len({id(state) for state in states}) == 19
    # The parse is deterministic: rebuilding yields an equal timeline, so a
    # scene-scoped cache can never serve a timeline a fresh build would
    # disagree with.
    assert CameraTimeline.from_manifest_layers(_MANIFEST) == timeline


def test_capability_forwards_the_scene_timeline_to_the_sampler() -> None:
    timeline = CameraTimeline.from_manifest_layers(_MANIFEST)
    capability = CapabilitiesCameraProjection()

    via_capability = capability.compute_frame_camera_state(
        _MANIFEST,
        _LAYER_IMAGES,
        {},
        100,
        _SCENE_SIZE,
        _SCENE_ORIGIN,
        _SCENE_SCALE,
        _CAMERA_DISTANCE,
        timeline=timeline,
    )
    via_utility = _sample(100, timeline)

    assert via_capability == via_utility


def test_capability_without_a_timeline_still_samples() -> None:
    capability = CapabilitiesCameraProjection()

    state = capability.compute_frame_camera_state(
        _MANIFEST,
        _LAYER_IMAGES,
        {},
        45,
        _SCENE_SIZE,
        _SCENE_ORIGIN,
        _SCENE_SCALE,
        _CAMERA_DISTANCE,
    )

    assert state == _sample(45, None)
