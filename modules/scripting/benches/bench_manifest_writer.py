"""Benchmark manifest generation (in-memory, no disk I/O)."""

from modules.scripting.src.capabilities_scripting_manifest_writer import (
    CapabilitiesScriptingManifestWriter,
)


def test_bench_generate_manifest(benchmark, build_manifest):
    """Build a scripting manifest from a timeline (no file write)."""
    benchmark(build_manifest)


def test_bench_write_manifest_json(benchmark, timeline, layer_bounds, tmp_path):
    """Serialize a manifest to JSON on disk (temp path, isolated)."""
    writer = CapabilitiesScriptingManifestWriter()
    manifest = writer.generate_manifest(timeline, layer_bounds)
    out = tmp_path / "manifest.json"

    def _write() -> None:
        writer.create_scripting_manifest(manifest, str(out))

    benchmark(_write)
