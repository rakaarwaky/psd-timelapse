"""P0 acceptance test for the real PSD to MP4 pipeline."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest
from psd_tools import PSDImage

from modules.compositor.src.root_psd_to_mp4_entry import PsdToMp4Pipeline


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
        "design center",
        "design right",
        "design left",
    ]
    assert all(not layer.is_group() for layer in root_layers)

    output_path = tmp_path / "sycan-front-shirt.mp4"
    result = PsdToMp4Pipeline().render(
        fixture,
        output_path,
        tmp_path / "manifests",
    )

    assert result.total_frames == 240
    assert result.fps == 30.0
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
    assert int(stream["nb_frames"]) == 240
