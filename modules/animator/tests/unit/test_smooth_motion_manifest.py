from types import SimpleNamespace

from modules.animator.src.capabilities_animator_manifest_writer import (
    AdapterAnimatorManifestWriter,
    _silk_ease,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    CANVAS_CENTER_X,
    CANVAS_CENTER_Y,
    OFFSCREEN_LEFT,
)


def _manifest_for(layer: SimpleNamespace) -> SimpleNamespace:
    return SimpleNamespace(
        fps=30.0,
        total_frames=11,
        duration_seconds=11 / 30,
        layers=[layer],
    )


def test_silk_ease_is_bounded_and_non_linear() -> None:
    values = [_silk_ease(index / 10) for index in range(11)]

    assert values[0] == 0.0
    assert values[-1] == 1.0
    assert all(left <= right for left, right in zip(values, values[1:]))
    assert values[3] != 0.3


def test_brush_keyframes_use_smooth_progress() -> None:
    layer = SimpleNamespace(
        id="brush",
        animation_type="brush",
        visible_range=(0, 10),
        clip_duration=0.0,
        source_direction="left",
    )

    manifest = AdapterAnimatorManifestWriter().generate_manifest(_manifest_for(layer))
    keyframes = manifest.layers["brush"].brush_keyframes

    assert keyframes[0].pressure == 0.0
    assert keyframes[-1].pressure == 1.0
    assert keyframes[3].pressure != 0.3
    assert all(
        left.pressure <= right.pressure
        for left, right in zip(keyframes, keyframes[1:])
    )


def test_drag_keyframes_follow_a_subtle_arc_and_land_on_target() -> None:
    layer = SimpleNamespace(
        id="drag",
        name="design left",
        animation_type="drag",
        visible_range=(0, 10),
        clip_duration=0.0,
        source_direction="left",
    )

    manifest = AdapterAnimatorManifestWriter().generate_manifest(_manifest_for(layer))
    keyframes = manifest.layers["drag"].drag_keyframes

    assert keyframes[0].x == OFFSCREEN_LEFT
    assert keyframes[-1].x == CANVAS_CENTER_X
    assert keyframes[-1].y == CANVAS_CENTER_Y
    assert keyframes[5].y != CANVAS_CENTER_Y


def test_center_drag_starts_inside_canvas_when_entering_from_bottom() -> None:
    layer = SimpleNamespace(
        id="center",
        name="design center",
        animation_type="drag",
        visible_range=(210, 330),
        clip_duration=0.0,
        source_direction="bottom",
    )

    manifest = AdapterAnimatorManifestWriter().generate_manifest(_manifest_for(layer))
    keyframes = manifest.layers["center"].drag_keyframes

    assert keyframes[0].y == CANVAS_CENTER_Y - 180.0
    assert keyframes[0].y < CANVAS_CENTER_Y
    assert keyframes[-1].y == CANVAS_CENTER_Y
