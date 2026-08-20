"""Integration tests for the composed Animator pipeline."""

import json

import pytest

from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.root_animator_container import AnimatorContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import CompositorManifest
from modules.shared.src.scripting.taxonomy_scripting_vo import LayerManifest


def _manifest() -> CompositorManifest:
    return CompositorManifest(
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

    with pytest.raises(KeyError, match="bounds"):
        ManifestWriter.read_scripting_manifest(FilePath(value=str(path)))
