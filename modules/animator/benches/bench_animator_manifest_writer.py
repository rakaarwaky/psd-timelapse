"""Benchmark the Animator manifest writer: read (parse) and write (serialize)."""

import json

import pytest

from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.root_animator_container import AnimatorContainer
from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorManifestVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)

_LAYER = LayerManifest(
    id="layer_1",
    name="Bench",
    bounds=Rect2D(x=100.0, y=200.0, width=500.0, height=100.0),
    sequence_folder="layer_1/",
    animation_type="brush",
    motion="horizontal",
    source_direction="left",
    visible_range=(0, 90),
    duration=2.5,
    clip_duration=0.5,
)


def _scripting_manifest_file(tmp_path) -> FilePath:
    manifest = ScriptingManifest(
        psd_path="bench.psd",
        total_frames=90,
        fps=30.0,
        duration_seconds=3.0,
        layers=[_LAYER],
    )
    path = tmp_path / "scripting-manifest.json"
    path.write_text(manifest.to_json(), encoding="utf-8")
    return FilePath(value=str(path))


def _animator_manifest() -> AnimatorManifestVO:
    return AnimatorContainer().orchestrator.calculate_timeline(
        ScriptingManifest(
            psd_path="bench.psd",
            total_frames=90,
            fps=30.0,
            duration_seconds=3.0,
            layers=[_LAYER],
        )
    )


@pytest.fixture()
def _manifest_payload(tmp_path):
    payload = _animator_manifest().to_json()
    out = tmp_path / "animator-manifest.json"
    out.write_text(payload, encoding="utf-8")
    return out


def test_bench_read_scripting_manifest(benchmark, tmp_path):
    """Parse one scripting manifest from disk into typed VOs."""
    source = _scripting_manifest_file(tmp_path)
    result = benchmark(ManifestWriter.read_scripting_manifest, source)
    assert result.layers


def test_bench_write_animator_manifest_json(benchmark, tmp_path):
    """Serialize one Animator manifest to JSON on disk."""
    out = tmp_path / "animator-manifest.json"
    benchmark(
        ManifestWriter().create_animator_manifest,
        _animator_manifest(),
        FilePath(value=str(out)),
        FilePath(value="bench.psd"),
    )


def test_bench_to_json_serialization(benchmark, _manifest_payload):
    """Pure in-memory dataclass -> JSON string cost."""
    text = benchmark(lambda: json.dumps(json.loads(_manifest_payload.read_text())))
    assert text
