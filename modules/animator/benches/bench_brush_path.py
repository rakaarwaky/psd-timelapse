"""Benchmark the brush path generator and animator manifest build."""


from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.shared.src.animator.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D

_WIDE = Rect2D(x=100.0, y=200.0, width=500.0, height=100.0)
_RANGE = FrameRangeVO(start=FrameNumber(0), end=FrameNumber(75))


def test_bench_generate_brush_path(benchmark):
    benchmark(BrushPathAnimator.generate_brush_path, _WIDE, _RANGE)


def test_bench_build_animator_manifest(benchmark, tmp_path):
    """Serialize one small Animator manifest to JSON (isolated temp file)."""
    from modules.animator.src.root_animator_container import AnimatorContainer
    from modules.shared.src.common.taxonomy_manifest_vo import (
        LayerManifest,
        ScriptingManifest,
    )

    manifest = ScriptingManifest(
        psd_path="bench.psd",
        total_frames=90,
        fps=30.0,
        duration_seconds=3.0,
        layers=[
            LayerManifest(
                id="layer_1",
                name="Bench",
                bounds=_WIDE,
                sequence_folder="layer_1/",
                animation_type="brush",
                motion="horizontal",
                source_direction="left",
                visible_range=(0, 90),
                duration=2.5,
                clip_duration=0.5,
            )
        ],
    )
    animator_manifest = AnimatorContainer().orchestrator.calculate_timeline(manifest)
    out = tmp_path / "animator-manifest.json"

    benchmark(
        ManifestWriter().create_animator_manifest,
        animator_manifest,
        FilePath(value=str(out)),
        FilePath(value="bench.psd"),
    )
