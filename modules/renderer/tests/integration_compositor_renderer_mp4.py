"""End-to-end integration: System -> Compositor -> Renderer -> MP4."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    FrameRate,
    Uuid,
)
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline

_FIXTURE_PSD = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"


@pytest.mark.skipif(
    shutil.which("ffmpeg") is None, reason="FFmpeg binary not on PATH"
)
def test_system_pipeline_renders_fixture_psd_to_mp4(tmp_path: Path) -> None:
    """One fixture PSD flows through the compositor scene graph into a real MP4."""
    config = PsdToMp4Config(width=540, height=960, crf=28, preset="veryfast")
    compositor = CompositorContainer(config=config)
    renderer = RendererContainer()
    pipeline = CapabilitiesSystemPipeline(
        compositor.orchestrator, renderer.orchestrator
    )
    output_path = tmp_path / "output.mp4"
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)

    request = RenderRequestVO(
        input_path=PsdFilePathVO(value=str(_FIXTURE_PSD)),
        output_path=FilePath(value=str(output_path)),
        workspace_path=FilePath(value=str(workspace)),
    )

    stages: list[PipelineStage] = []

    def capture(progress: PipelineProgress) -> None:
        stages.append(progress.stage)

    result = pipeline.render(Uuid(), request, capture)

    video_path = Path(result.video_path.value)
    assert video_path == output_path.resolve()
    assert video_path.is_file()
    assert video_path.stat().st_size > 0
    assert isinstance(result.total_frames, FrameCount)
    assert result.total_frames.value > 0
    assert isinstance(result.frame_rate, FrameRate)
    assert result.frame_rate.fps > 0
    assert Path(result.scripting_manifest_path.value).is_file()
    assert Path(result.animator_manifest_path.value).is_file()
    assert any(
        stage in stages
        for stage in (
            PipelineStage.PLANNING,
            PipelineStage.COMPOSITING,
            PipelineStage.ENCODING,
            PipelineStage.COMPLETED,
        )
    )
