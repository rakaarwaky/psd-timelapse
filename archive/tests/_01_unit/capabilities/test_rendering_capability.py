"""
Tujuan:
    Verifikasi fungsionalitas RenderingAgent dalam mengorkestrasi pipeline rendering production.
Masalah:
    RenderingAgent sebelumnya hanya berisi placeholder dummy_frame.
Solusi:
    Implementasi unit test yang memvalidasi integrasi dengan PipelineManager,
    mekanisme pembatalan (cancellation), dan pelaporan progress.
"""

import asyncio
from unittest.mock import MagicMock, patch

import pytest

from tests._00_foundation.domain_imports import (
    RenderingAgent,
    TimelineAggregate,
)


class AsyncMock(MagicMock):
    async def __call__(self, *args, **kwargs):
        return super(AsyncMock, self).__call__(*args, **kwargs)


@pytest.fixture
def mock_timeline():
    timeline = MagicMock(spec=TimelineAggregate)
    timeline.duration_frames = 100
    timeline.fps = 30
    timeline.duration_seconds = 3.33
    timeline.total_duration = 3.33
    timeline.actions = []
    return timeline


@pytest.fixture
def rendering_agent():
    return RenderingAgent()


def test_rendering_agent_orchestrate_success(rendering_agent, mock_timeline):
    """Test successful render loop execution."""

    async def run_test():
        # Setup mocks
        mock_compositor = MagicMock()
        mock_layer_provider = MagicMock()

        # Mock RenderingAgent's infra and factories
        rendering_agent.infra = MagicMock()
        rendering_agent.infra.video_port = MagicMock()
        rendering_agent.infra.backend = MagicMock()

        mock_anim_controller = MagicMock()
        rendering_agent.animator_factory = MagicMock(return_value=mock_anim_controller)

        # Mock PipelineManager
        with patch(
            "src.core._02_capabilities._04_rendering.rendering_agent.pipelines.PipelineManager"
        ) as MockPipeline:
            mock_pipeline_inst = MagicMock()
            MockPipeline.return_value = mock_pipeline_inst

            # Mock frame iteration - return a generator
            def frame_gen(**kwargs):
                for i in range(100):
                    yield (i, MagicMock())

            mock_pipeline_inst.iterate_frames.side_effect = frame_gen

            # Action
            result = await rendering_agent.run_render_loop(
                timeline=mock_timeline,
                compositor=mock_compositor,
                layer_provider=mock_layer_provider,
            )

            # Verify
            assert result.is_ok
            stats = result.unwrap()
            assert stats.completed_frames == 100

    asyncio.run(run_test())


def test_rendering_agent_cancellation(rendering_agent, mock_timeline):
    """Test render loop cancellation."""

    async def run_test():
        # Setup mocks
        mock_compositor = MagicMock()
        mock_layer_provider = MagicMock()
        rendering_agent.infra = MagicMock()
        rendering_agent.infra.video_port = MagicMock()
        rendering_agent.infra.backend = MagicMock()
        rendering_agent.animator_factory = MagicMock(return_value=MagicMock())

        with patch(
            "src.core._02_capabilities._04_rendering.rendering_agent.pipelines.PipelineManager"
        ) as MockPipeline:
            mock_pipeline_inst = MagicMock()
            MockPipeline.return_value = mock_pipeline_inst

            # Custom iterator that cancels after 5 frames
            def frame_gen(**kwargs):
                for i in range(10):
                    if i == 5:
                        rendering_agent.cancel_render_loop()
                    yield (i, MagicMock())

            mock_pipeline_inst.iterate_frames.side_effect = frame_gen

            # Action
            result = await rendering_agent.run_render_loop(
                timeline=mock_timeline,
                compositor=mock_compositor,
                layer_provider=mock_layer_provider,
            )

            # Verify
            assert result.is_err
            assert "cancelled" in str(result.error).lower()

    asyncio.run(run_test())


def test_rendering_agent_progress_reporting(rendering_agent, mock_timeline):
    """Test if progress_callback is called."""

    async def run_test():
        # Setup mocks
        progress_calls = []

        def progress_callback(event):
            progress_calls.append(event)

        mock_compositor = MagicMock()
        mock_layer_provider = MagicMock()
        rendering_agent.infra = MagicMock()
        rendering_agent.infra.video_port = MagicMock()
        rendering_agent.infra.backend = MagicMock()
        rendering_agent.animator_factory = MagicMock(return_value=MagicMock())

        with patch(
            "src.core._02_capabilities._04_rendering.rendering_agent.pipelines.PipelineManager"
        ) as MockPipeline:
            mock_pipeline_inst = MagicMock()
            MockPipeline.return_value = mock_pipeline_inst

            # Mock iterate_frames to trigger progress callback
            def frame_gen(progress_callback=None, **kwargs):
                if progress_callback:
                    progress_callback(50, 100)
                yield (50, MagicMock())

            mock_pipeline_inst.iterate_frames.side_effect = frame_gen

            # Action
            await rendering_agent.run_render_loop(
                timeline=mock_timeline,
                compositor=mock_compositor,
                layer_provider=mock_layer_provider,
                progress_callback=progress_callback,
            )

            # Verify
            assert len(progress_calls) > 0

    asyncio.run(run_test())


def test_rendering_agent_error_handling(rendering_agent, mock_timeline):
    """Test error handling in render loop."""

    async def run_test():
        # Setup mocks
        rendering_agent.infra = MagicMock()
        rendering_agent.infra.video_port = MagicMock()
        rendering_agent.infra.backend = MagicMock()
        rendering_agent.animator_factory = MagicMock(return_value=MagicMock())

        # Mock PipelineManager to return error early
        with patch(
            "src.core._02_capabilities._04_rendering.rendering_agent.pipelines.PipelineManager"
        ) as MockPipeline:
            mock_pipeline_inst = MagicMock()
            MockPipeline.return_value = mock_pipeline_inst

            # Mock iterate_frames to raise exception during iteration
            def frame_gen(**kwargs):
                yield (0, MagicMock())
                raise Exception("Pipeline Crash")

            mock_pipeline_inst.iterate_frames.side_effect = frame_gen

            # Action
            result = await rendering_agent.run_render_loop(
                timeline=mock_timeline,
                compositor=MagicMock(),
                layer_provider=MagicMock(),
            )

            # Verify
            assert result.is_err
            assert "Pipeline Crash" in str(result.error)

    asyncio.run(run_test())
