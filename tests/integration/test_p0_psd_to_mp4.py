"""P0 acceptance test for the real PSD to MP4 pipeline."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest
from psd_tools import PSDImage

from modules.compositor.src.root_compositor_container import PsdToMp4Pipeline
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)


@pytest.mark.integration
def test_sycan_front_shirt_psd_to_mp4(tmp_path: Path) -> None:
    """Encode the checked-in PSD fixture and verify the resulting MP4 stream."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        pytest.fail("ffprobe is required for the P0 acceptance test")

    repository_root = Path(__file__).resolve().parents[2]
    fixture = repository_root / "tests/fixtures/psd-sycan/sycan-front-shirt.psd"
    root_layers = list(PSDImage.open(fixture))
    assert [layer.name for layer in root_layers] == [
        "mockup only hoodie",
        "design left",
        "design right",
        "design center",
    ]
    assert all(not layer.is_group() for layer in root_layers)

    output_path = tmp_path / "sycan-front-shirt.mp4"
    progress_updates: list[PipelineProgress] = []
    pipeline: PsdToMp4Pipeline | None = None
    reentrant_checks = 0

    def collect_progress(snapshot: PipelineProgress) -> None:
        nonlocal reentrant_checks
        progress_updates.append(snapshot)
        if snapshot.stage is PipelineStage.PLANNING and reentrant_checks == 0:
            reentrant_checks += 1
            assert pipeline is not None
            with pytest.raises(RuntimeError, match="already in progress"):
                pipeline.render(
                    fixture,
                    tmp_path / "second-video.mp4",
                    tmp_path / "second-manifests",
                )

    pipeline = PsdToMp4Pipeline(progress_callback=collect_progress)
    result = pipeline.render(
        fixture,
        output_path,
        tmp_path / "manifests",
    )

    assert result.total_frames == 330
    assert result.fps == 30.0

    scripting_manifest = json.loads(result.scripting_manifest_path.read_text(encoding="utf-8"))
    manifest_order = [layer["name"] for layer in scripting_manifest["layers"]]
    assert manifest_order == [
        "mockup only hoodie",
        "design left",
        "design right",
        "design center",
    ]
    layers_by_name = {layer["name"]: layer for layer in scripting_manifest["layers"]}
    assert layers_by_name["mockup only hoodie"]["visible_range"] == [0, 330]
    assert layers_by_name["design left"]["visible_range"] == [0, 105]
    assert layers_by_name["design right"]["visible_range"] == [105, 210]
    assert layers_by_name["design center"]["visible_range"] == [210, 330]
    assert layers_by_name["design center"]["clip_duration"] == 1.0
    assert layers_by_name["design right"]["clip_duration"] == 1.0
    assert layers_by_name["design left"]["clip_duration"] == 1.0
    assert layers_by_name["design left"]["source_direction"] == "top"
    assert layers_by_name["design right"]["source_direction"] == "top"
    assert layers_by_name["design center"]["source_direction"] == "bottom"

    animator_manifest = json.loads(result.animator_manifest_path.read_text(encoding="utf-8"))
    center_layer_id = layers_by_name["design center"]["id"]
    center_motion = animator_manifest["layers"][center_layer_id]["motion_keyframes"]
    center_by_frame = {keyframe["frame"]: keyframe for keyframe in center_motion}
    assert center_by_frame[299]["y"] > center_by_frame[300]["y"]
    assert center_by_frame[300]["y"] == 540.0
    assert center_by_frame[330]["y"] == 540.0
    for layer_name in ("design right", "design left"):
        layer_id = layers_by_name[layer_name]["id"]
        animator_layer = animator_manifest["layers"][layer_id]
        assert all(
            keyframe["opacity"] == 1.0
            for keyframe in animator_layer["motion_keyframes"]
        )
        assert animator_layer["brush_keyframes"][0]["pressure"] == 0.0
        assert animator_layer["brush_keyframes"][-1]["pressure"] == 1.0
    assert result.video_path == output_path
    assert output_path.stat().st_size > 0

    probe = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,r_frame_rate,nb_frames",
            "-of",
            "json",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    stream = json.loads(probe.stdout)["streams"][0]
    assert stream["codec_name"] == "h264"
    assert stream["width"] == 1080
    assert stream["height"] == 1920
    assert stream["r_frame_rate"] == "30/1"
    assert int(stream["nb_frames"]) == 330

    observed_stages: list[PipelineStage] = []
    for snapshot in progress_updates:
        if not observed_stages or observed_stages[-1] is not snapshot.stage:
            observed_stages.append(snapshot.stage)
        if snapshot.total > 0:
            assert 0 <= snapshot.current <= snapshot.total
    assert observed_stages == [
        PipelineStage.VALIDATING,
        PipelineStage.PLANNING,
        PipelineStage.ANIMATING,
        PipelineStage.COMPOSITING,
        PipelineStage.ENCODING,
        PipelineStage.COMPLETED,
    ]
    assert pipeline.stage is PipelineStage.COMPLETED
    assert progress_updates[-1].percent == 100.0
