"""Integration tests for the composed Animator pipeline."""

import json

import pytest

from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.root_animator_container import AnimatorContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)


def _manifest() -> ScriptingManifest:
    return ScriptingManifest(
        psd_path="artwork.psd",
        total_frames=30,
        fps=30.0,
        duration_seconds=1.0,
        layers=[
            LayerManifest(
                id="layer_1",
                name="Hero",
                bounds=Rect2D(x=100.0, y=200.0, width=300.0, height=100.0),
                sequence_folder="layer_1/",
                animation_type="drag",
                motion="horizontal",
                source_direction="left",
                visible_range=(0, 30),
                duration=1.0,
                clip_duration=0.0,
            )
        ],
    )


def test_composed_animator_preserves_metadata_and_target_geometry() -> None:
    result = AnimatorContainer().orchestrator.calculate_timeline(_manifest())
    layer = result.layers["layer_1"]

    assert layer.name == "Hero"
    assert layer.animation_type == "drag"
    assert layer.bounds == Rect2D(x=100.0, y=200.0, width=300.0, height=100.0)
    assert layer.frame_range.start.value == 0
    assert layer.frame_range.end.value == 30
    assert layer.drag_keyframes[-1].x == 250.0
    assert layer.drag_keyframes[-1].y == 250.0


def test_manifest_reader_rejects_missing_bounds(tmp_path) -> None:
    payload = {
        "psd_path": "artwork.psd",
        "total_frames": 30,
        "fps": 30.0,
        "duration_seconds": 1.0,
        "layers": [
            {
                "id": "layer_1",
                "name": "Hero",
                "sequence_folder": "layer_1/",
                "animation_type": "drag",
                "motion": "horizontal",
                "source_direction": "left",
                "visible_range": [0, 30],
                "duration": 1.0,
                "clip_duration": 0.0,
            }
        ],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    manifest_path = FilePath(value=str(path))

    with pytest.raises(ValueError, match="bounds"):
        ManifestWriter.read_scripting_manifest(manifest_path)


def test_hidden_layer_visibility_propagates_to_animator_manifest() -> None:
    manifest = _manifest()
    hidden = LayerManifest(
        id="layer_2",
        name="Hidden",
        bounds=Rect2D(x=0.0, y=0.0, width=10.0, height=10.0),
        sequence_folder="layer_2/",
        animation_type="none",
        motion="",
        source_direction="center",
        visible_range=(0, 30),
        duration=0.0,
        clip_duration=0.0,
        visible=False,
    )
    manifest.layers.append(hidden)

    result = AnimatorContainer().orchestrator.calculate_timeline(manifest)

    assert result.layers["layer_1"].visible is True
    assert result.layers["layer_2"].visible is False
