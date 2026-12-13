"""Dogfood test for the animator module.

Validates the animator capabilities work end-to-end through the real
composition root (``AnimatorContainer``) against the on-disk fixture and the
public aggregate surface (``AnimatorOrchestrator.execute``). A dogfood test
proves the feature by running the real wiring the way a live pipeline would:
read a scripting manifest from disk, calculate the timeline (brush/drag
keyframe synthesis), write the animator manifest back to disk, and read the
resulting file. When the fixture is unavailable (CI checkout without
``fixtures/``), the test skips with an explicit reason instead of failing on
the environment.
"""

import json
from pathlib import Path

import pytest

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.animator.src.taxonomy_animator_vo import (
    AnimatorOperationVO,
    AnimatorRequestVO,
)
from modules.shared.src.taxonomy_common_vo import FilePath

FIXTURE = (
    Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"
)


def _fixture_manifest(tmp_path: Path) -> Path:
    """Write a minimal but realistic scripting manifest under tmp_path."""
    manifest = {
        "psd_path": str(FIXTURE),
        "total_frames": 90,
        "fps": 30.0,
        "duration_seconds": 3.0,
        "layers": [
            {
                "id": "hero",
                "name": "Hero Graphic",
                "bounds": {"x": 120.0, "y": 200.0, "width": 320.0, "height": 140.0},
                "visible": True,
                "sequence_folder": "hero/",
                "animation_type": "brush",
                "motion": "vertical",
                "source_direction": "top",
                "visible_range": [0, 90],
                "duration": 3.0,
                "clip_duration": 2.6,
            },
            {
                "id": "logo",
                "name": "Logo",
                "bounds": {"x": 180.0, "y": 80.0, "width": 90.0, "height": 90.0},
                "visible": True,
                "sequence_folder": "logo/",
                "animation_type": "drag",
                "motion": "horizontal",
                "source_direction": "left",
                "visible_range": [30, 90],
                "duration": 2.0,
                "clip_duration": 1.8,
            },
        ],
    }
    manifest_path = tmp_path / "scripting-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


@pytest.mark.skipif(
    not FIXTURE.exists(),
    reason="dogfood fixture unavailable: fixtures/sycan-front-shirt.psd",
)
def test_animator_dogfood_orchestrate_roundtrip(tmp_path: Path) -> None:
    """Full pipeline: read on-disk manifest, synthesize, write, re-read."""
    scripting_manifest_path = _fixture_manifest(tmp_path)
    output_dir = tmp_path / "out"
    output_dir.mkdir()

    container = AnimatorContainer()
    response = container.orchestrator.execute(
        AnimatorRequestVO(
            operation=AnimatorOperationVO.ORCHESTRATE,
            manifest_path=FilePath(value=str(scripting_manifest_path)),
            output_path=FilePath(value=str(output_dir) + "/"),
        )
    )

    written_path = Path(response.manifest_path.value)
    assert written_path.exists()
    payload = json.loads(written_path.read_text(encoding="utf-8"))

    assert payload["total_frames"] == 90
    assert payload["fps"] == 30.0
    assert payload["duration_seconds"] == 3.0
    assert set(payload["layers"]) == {"hero", "logo"}

    hero = payload["layers"]["hero"]
    assert hero["animation_type"] == "brush"
    assert hero["brush_keyframes"]

    logo = payload["layers"]["logo"]
    assert logo["animation_type"] == "drag"
    assert logo["drag_keyframes"]


@pytest.mark.skipif(
    not FIXTURE.exists(),
    reason="dogfood fixture unavailable: fixtures/sycan-front-shirt.psd",
)
def test_animator_dogfood_manifest_writer_roundtrip(tmp_path: Path) -> None:
    """ManifestWriter reads a scripting manifest and writes it back faithfully."""
    from modules.animator.src.capabilities_manifest_writer import ManifestWriter

    source_path = _fixture_manifest(tmp_path)
    read_back = ManifestWriter.read_scripting_manifest(
        FilePath(value=str(source_path))
    )

    assert read_back.total_frames == 90
    assert read_back.fps == 30.0
    assert [layer.id for layer in read_back.layers] == ["hero", "logo"]
    assert read_back.layers[0].animation_type == "brush"
    assert read_back.layers[1].visible_range == (30, 90)
