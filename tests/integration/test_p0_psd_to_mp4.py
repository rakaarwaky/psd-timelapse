"""P0 acceptance test for the real PSD to MP4 pipeline."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from psd_tools import PSDImage

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.system.taxonomy_system_error import SystemControllerError
from modules.shared.src.system.taxonomy_system_vo import (
    ProgressSnapshotVO,
    RenderRequestVO,
)
from modules.system.src.root_system_container import SystemContainer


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
    progress_updates: list[ProgressSnapshotVO] = []
    controller = None
    reentrant_checks = 0

    def collect_progress(snapshot: ProgressSnapshotVO) -> None:
        nonlocal reentrant_checks
        progress_updates.append(snapshot)
        if snapshot.progress.stage is PipelineStage.PLANNING and reentrant_checks == 0:
            reentrant_checks += 1
            assert controller is not None
            with pytest.raises(SystemControllerError, match="already active"):
                controller.start_render(
                    RenderRequestVO(
                        input_path=PsdFilePathVO(value=str(fixture)),
                        output_path=FilePath(value=str(tmp_path / "second-video.mp4")),
                    )
                )

    controller = SystemContainer().orchestrator
    handle = controller.start_render(
        RenderRequestVO(
            input_path=PsdFilePathVO(value=str(fixture)),
            output_path=FilePath(value=str(output_path)),
            workspace_path=FilePath(value=str(tmp_path / "manifests")),
        ),
        progress_callback=collect_progress,
    )
    result = controller.wait_for_completion(handle.run_id)

    assert result.total_frames.value == 270
    assert result.frame_rate.fps == 30.0

    assert result.scripting_manifest_path is not None
    scripting_manifest = json.loads(
        Path(result.scripting_manifest_path.value).read_text(encoding="utf-8")
    )
    manifest_order = [layer["name"] for layer in scripting_manifest["layers"]]
    assert manifest_order == [
        "mockup only hoodie",
        "design left",
        "design right",
        "design center",
    ]
    layers_by_name = {layer["name"]: layer for layer in scripting_manifest["layers"]}
    assert layers_by_name["mockup only hoodie"]["visible_range"] == [0, 270]
    assert layers_by_name["design left"]["visible_range"] == [0, 90]
    assert layers_by_name["design right"]["visible_range"] == [90, 180]
    assert layers_by_name["design center"]["visible_range"] == [180, 285]
    assert layers_by_name["design center"]["clip_duration"] == 0.5
    assert layers_by_name["design right"]["clip_duration"] == 0.5
    assert layers_by_name["design left"]["clip_duration"] == 0.5
    assert layers_by_name["design left"]["source_direction"] == "top"
    assert layers_by_name["design right"]["source_direction"] == "top"
    assert layers_by_name["design center"]["source_direction"] == "bottom"

    assert result.animator_manifest_path is not None
    animator_manifest = json.loads(
        Path(result.animator_manifest_path.value).read_text(encoding="utf-8")
    )
    center_layer_id = layers_by_name["design center"]["id"]
    center_motion = animator_manifest["layers"][center_layer_id]["motion_keyframes"]
    center_by_frame = {keyframe["frame"]: keyframe for keyframe in center_motion}
    assert center_by_frame[254]["y"] > center_by_frame[255]["y"]
    assert center_by_frame[180]["y"] > center_by_frame[254]["y"]
    for layer_name in ("design right", "design left"):
        layer_id = layers_by_name[layer_name]["id"]
        animator_layer = animator_manifest["layers"][layer_id]
        assert all(
            keyframe["opacity"] == 1.0
            for keyframe in animator_layer["motion_keyframes"]
        )
        assert animator_layer["brush_keyframes"][0]["pressure"] == 0.0
        assert animator_layer["brush_keyframes"][-1]["pressure"] == 1.0
    assert result.video_path is not None
    assert Path(result.video_path.value) == output_path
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
    assert int(stream["nb_frames"]) == 270

    observed_stages: list[PipelineStage] = []
    for snapshot in progress_updates:
        stage = snapshot.progress.stage
        if not observed_stages or observed_stages[-1] is not stage:
            observed_stages.append(stage)
        if snapshot.progress.total > 0:
            assert 0 <= snapshot.progress.current <= snapshot.progress.total
    assert observed_stages == [
        PipelineStage.VALIDATING,
        PipelineStage.PLANNING,
        PipelineStage.ANIMATING,
        PipelineStage.COMPOSITING,
        PipelineStage.ENCODING,
        PipelineStage.COMPLETED,
    ]
    assert controller.get_state(handle.run_id) is PipelineStage.COMPLETED
    assert progress_updates[-1].percent == 100.0
