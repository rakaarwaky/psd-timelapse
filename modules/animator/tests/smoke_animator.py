"""Smoke test: Animator boots and answers under five seconds."""

import json
import tempfile
import time
import unittest
from pathlib import Path

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)


def _scripting_manifest(path: Path) -> Path:
    manifest = ScriptingManifest(
        psd_path="smoke.psd",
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
    path.write_text(manifest.to_json(), encoding="utf-8")
    return path


class TestAnimatorSmoke(unittest.TestCase):
    """The only Animator container must boot and answer quickly."""

    def test_smoke_container_boots_and_produces_manifest(self):
        started = time.perf_counter()
        with tempfile.TemporaryDirectory() as directory:
            scripting_path = _scripting_manifest(Path(directory) / "in.json")
            output = FilePath(value=str(Path(directory) / "out.json"))
            saved = (
                AnimatorContainer()
                .orchestrator.orchestrate(
                    FilePath(value=str(scripting_path)),
                    output_path=output,
                    psd_path=FilePath(value="smoke.psd"),
                )
            )
            payload = json.loads(Path(saved.value).read_text(encoding="utf-8"))
        elapsed = time.perf_counter() - started

        self.assertIn("layer_1", payload["layers"])
        self.assertLess(elapsed, 5.0, f"boot+orchestrate took {elapsed:.2f}s")


if __name__ == "__main__":
    unittest.main()
