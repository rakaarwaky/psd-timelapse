"""Unit tests for the persistent background opacity fade generator."""

import pytest

from modules.animator.src.taxonomy_animator_constant import (
    BG_FADE_OPACITY,
    BG_FADE_SPAN,
)
from modules.animator.src.utility_animator_bg_fade import generate_bg_fade_keyframes
from modules.animator.src.utility_motion_quality import motion_quality_issues
from modules.scripting.src.taxonomy_manifest_vo import LayerManifest, ScriptingManifest


def _layer(
    lid: str,
    animation_type: str,
    visible_range: tuple[int, int],
) -> LayerManifest:
    return LayerManifest(
        id=lid,
        name=lid,
        bounds=(0, 0, 100, 100),
        visible=True,
        sequence_folder=f"{lid}/",
        animation_type=animation_type,
        motion="",
        source_direction="center",
        visible_range=visible_range,
        duration=0,
        clip_duration=0,
        blend_mode="normal",
        mask_texture_path=None,
    )


def _manifest(layers: list[LayerManifest], total_frames: int) -> ScriptingManifest:
    return ScriptingManifest(
        psd_path="test.psd",
        total_frames=total_frames,
        fps=30,
        duration_seconds=total_frames / 30,
        layers=layers,
    )


def test_persistent_bg_layer_gets_fade_keyframes() -> None:
    """A persistent bg layer spanning [0, total-1] gets opacity dips at boundaries."""
    layers = [
        _layer("bg", "none", (0, 99)),
        _layer("art1", "brush", (10, 30)),
        _layer("art2", "drag", (50, 70)),
    ]
    manifest = _manifest(layers, total_frames=100)
    kfs = generate_bg_fade_keyframes(manifest, "bg", 0, 99)

    assert len(kfs) == 100  # one keyframe per frame
    # Contiguous frames
    for i in range(1, len(kfs)):
        assert kfs[i].frame == kfs[i - 1].frame + 1

    by_frame = {kf.frame: kf for kf in kfs}
    # Symmetric dip: the boundary frame itself is at the dip minimum.
    assert by_frame[10].opacity == BG_FADE_OPACITY
    assert by_frame[50].opacity == BG_FADE_OPACITY
    # Frames SPAN before the boundary are also dimmed (symmetric side).
    assert by_frame[10 - BG_FADE_SPAN].opacity == 1.0
    assert by_frame[10 - 1].opacity == pytest.approx(
        BG_FADE_OPACITY + (1.0 - BG_FADE_OPACITY) * (1.0 / BG_FADE_SPAN)
    )
    # Frames SPAN after the boundary have eased back to full opacity.
    assert by_frame[10 + BG_FADE_SPAN].opacity == 1.0
    assert by_frame[50 + BG_FADE_SPAN].opacity == 1.0
    # Opacity is full far from any boundary
    assert by_frame[0].opacity == 1.0
    assert by_frame[99].opacity == 1.0


def test_non_persistent_layer_gets_no_keyframes() -> None:
    """A layer that doesn't span the whole video gets no fade."""
    layers = [
        _layer("bg", "none", (5, 95)),  # not starting at 0
        _layer("art1", "brush", (10, 30)),
    ]
    manifest = _manifest(layers, total_frames=100)
    kfs = generate_bg_fade_keyframes(manifest, "bg", 5, 95)
    assert kfs == []


def test_no_animated_siblings_gets_no_keyframes() -> None:
    """A persistent bg with no animated layers gets no fade."""
    layers = [
        _layer("bg", "none", (0, 99)),
        _layer("other", "none", (0, 99)),
    ]
    manifest = _manifest(layers, total_frames=100)
    kfs = generate_bg_fade_keyframes(manifest, "bg", 0, 99)
    assert kfs == []


def test_bg_fade_keyframes_pass_motion_quality_check() -> None:
    """The generated contiguous sequence must pass the motion quality checker."""
    layers = [
        _layer("bg", "none", (0, 99)),
        _layer("art1", "brush", (10, 30)),
        _layer("art2", "drag", (50, 70)),
    ]
    manifest = _manifest(layers, total_frames=100)
    kfs = generate_bg_fade_keyframes(manifest, "bg", 0, 99)
    issues = motion_quality_issues(kfs)
    assert issues == (), f"unexpected quality issues: {issues}"


def test_bg_fade_span_constant() -> None:
    """BG_FADE_SPAN is 3 frames (~0.1 s at 30 fps)."""
    assert BG_FADE_SPAN == 3
    assert 0.0 < BG_FADE_OPACITY < 1.0
