"""RENDER-02 evidence: identical input streams produce identical MP4 outputs.

The certified-output claim in the Renderer FRD had no run-twice test (WP-05 item
5.1). Two independent pipeline runs of one fixture must hash to the same
SHA-256. Gated on ``PSD_RASTER_BACKEND=cpu``: the GPU path depends on the driver
and the Mesa build, so byte equality there is not a reproducible CI claim.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import pytest

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline

_FIXTURE_PSD = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"
_CPU_BACKEND = os.environ.get("PSD_RASTER_BACKEND", "").strip().lower() == "cpu"


def _render_fixture(run_dir: Path) -> Path:
    """Run the full System -> Compositor -> Renderer pipeline into *run_dir*.

    Fresh containers per call, so no cached scene, texture, or encoder state
    can carry from the first render into the second.
    """
    config = PsdToMp4Config(width=540, height=960, crf=28, preset="veryfast")
    compositor = CompositorContainer(config=config)
    renderer = RendererContainer()
    pipeline = CapabilitiesSystemPipeline(
        compositor.orchestrator, renderer.orchestrator
    )
    output_path = run_dir / "output.mp4"
    workspace = run_dir / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    request = RenderRequestVO(
        input_path=PsdFilePathVO(value=str(_FIXTURE_PSD)),
        output_path=FilePath(value=str(output_path)),
        workspace_path=FilePath(value=str(workspace)),
    )
    result = pipeline.render(Uuid(), request, lambda _progress: None)
    return Path(result.video_path.value)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.skipif(
    shutil.which("ffmpeg") is None, reason="FFmpeg binary not on PATH"
)
@pytest.mark.skipif(
    not _CPU_BACKEND, reason="determinism is gated on PSD_RASTER_BACKEND=cpu"
)
def test_rendering_one_fixture_twice_produces_identical_mp4(
    tmp_path: Path,
) -> None:
    """RENDER-02: two runs of one input stream are byte-for-byte identical."""
    first = _render_fixture(tmp_path / "first")
    second = _render_fixture(tmp_path / "second")

    assert first.is_file() and first.stat().st_size > 0
    assert second.is_file() and second.stat().st_size > 0
    assert _sha256(first) == _sha256(second)
