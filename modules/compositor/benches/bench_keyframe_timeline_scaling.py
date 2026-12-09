"""Focused scaling benchmarks: long keyframe sequences and many-layer camera timelines.

Two scaling risks from the backend performance review get a dedicated
measurement here, separate from the behavioural suites:

- keyframe selection over long drag/brush actions (keyframe count grows with
  action length — ``modules/animator`` emits one per frame);
- camera timeline sampling over many-layer documents (the per-frame manifest
  re-parse that scene-scoped ``CameraTimeline`` replaced).

Like every ``bench_*`` suite these measure throughput without asserting a
threshold, so they stay out of the normal pytest gate. Run them locally with:

    uv run pytest modules/compositor/benches/bench_keyframe_timeline_scaling.py \
        -o "python_files=bench_*.py"

Per-stage p95 numbers with an optional enforcement threshold live in
``scripts/perf_gate.py`` (separately scheduled).
"""

from __future__ import annotations

from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraTimeline,
)
from modules.compositor.src.utility_camera_framing import (
    compute_frame_camera_state,
)
from modules.compositor.src.utility_design_mockup_motion import (
    keyframe_from_index,
    validated_motion_keyframe_index,
)

# A drag action long enough that a per-frame full validation+scan would show:
# one keyframe per frame across 10k frames, the shape generate_drag_path emits.
_LONG_KEYFRAMES = [
    {"frame": frame, "x": 200.0 + frame * 0.5, "y": 900.0 - frame * 0.25}
    for frame in range(10_000)
]
_SAMPLE_FRAMES = list(range(0, 10_000, 7))  # ~1429 samples per iteration

# A many-layer document: 120 sequential animated shots, the shape a dense
# manifest produces for camera transition weighting.
_MANY_LAYER_MANIFEST: list[dict[str, object]] = [
    {
        "id": f"layer_{index}",
        "name": f"layer {index}",
        "animation_type": "drag" if index % 2 else "brush",
        "visible_range": [index * 40, index * 40 + 39],
    }
    for index in range(120)
]
_SAMPLED_CAMERA_FRAMES = [0, 15, 1_200, 2_400, 3_600, 4_785]


def test_bench_keyframe_index_build(benchmark) -> None:
    """Scene-preparation cost: validate and frame-number 10k keyframes once."""
    layer = {"motion_keyframes": _LONG_KEYFRAMES}

    benchmark(validated_motion_keyframe_index, layer)


def test_bench_keyframe_selection_long_sequence(benchmark) -> None:
    """Per-frame selection over a 10k-keyframe action (bisect path)."""
    index = validated_motion_keyframe_index({"motion_keyframes": _LONG_KEYFRAMES})

    def _sample_all_frames() -> int:
        hits = 0
        for frame in _SAMPLE_FRAMES:
            if keyframe_from_index(index, frame) is not None:
                hits += 1
        return hits

    benchmark(_sample_all_frames)


def test_bench_camera_timeline_build_many_layers(benchmark) -> None:
    """Scene-preparation cost: parse 120 layers' animation types and ranges."""
    benchmark(CameraTimeline.from_manifest_layers, _MANY_LAYER_MANIFEST)


def test_bench_camera_state_sampling_many_layers(benchmark) -> None:
    """Per-frame camera sampling with the scene timeline prebuilt."""
    timeline = CameraTimeline.from_manifest_layers(_MANY_LAYER_MANIFEST)

    def _sample_frames() -> int:
        total = 0
        for frame in _SAMPLED_CAMERA_FRAMES:
            state = compute_frame_camera_state(
                _MANY_LAYER_MANIFEST,
                {},
                {},
                frame,
                (1500, 1500),
                (0, 0),
                0.6,
                1800.0,
                ease=silk_ease,
                timeline=timeline,
            )
            total += int(state.position.z)
        return total

    benchmark(_sample_frames)
