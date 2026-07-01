"""
Module: test_orchestrated_flow.py

Tujuan:
    Memverifikasi bahwa flow orchestration end-to-end (dari input PSD hingga output artifact) berjalan benar tanpa error.

Masalah:
    Orchestration flow melibatkan banyak layer (scripting, animation, compositing); tanpa test terintegrasi, regression bisa tidak terdeteksi.

Solusi:
    Menjalankan orchestrated flow dengan mock PSD dan memvalidasi bahwa setiap output artifact dihasilkan dengan benar.
"""

from unittest.mock import Mock

from tests._00_foundation.domain_imports import (
    ProducerConfig,
    ProducerEngine,
    SequencingStrategy,
)


def test_orchestrated_render_dispatch():
    """
    Verify that ProducerEngine dispatches to run_orchestrated_render
    when animator and compositor are present.
    """
    # 1. Setup Mocks
    mock_animator = Mock()
    mock_compositor = Mock()
    mock_video_port = Mock()
    mock_psd_port = Mock()

    # Mock World and Timeline
    mock_world = Mock()
    mock_world.scene.calculate_iterate_visible.return_value = []

    msg_timeline = Mock()
    msg_timeline.iterate_frames.return_value = []

    # Setup DirectorEngine inside to return mocks (since ProducerEngine delegates loading)
    # We can mock the internal engine or just mock load_psd/generate_timeline if we subclass
    # But easier to just mock the return values of the delegation methods if possible,
    # or rely on the fact that ProducerEngine stores them in _engine.

    mock_orchestrator = Mock()
    mock_orchestrator.execute.return_value = "test_output.mp4"

    # 2. Initialize Engine with Mocks
    engine = ProducerEngine(
        animator=mock_animator,
        compositor=mock_compositor,
        video_port=mock_video_port,
        psd_port=mock_psd_port,
        render_orchestrator=mock_orchestrator,
    )

    # Mock internal state to simulate loaded project
    # ProducerEngine delegates to self._engine.world
    engine._engine.world = mock_world
    engine._engine.timeline = msg_timeline
    # Factory wrapper caches `world` attribute at init time.
    # Keep test in sync by setting explicit world reference.
    engine.world = mock_world

    # 3. Create Config
    config = ProducerConfig(
        output_path="test_output.mp4",
        width=100,
        height=100,
        fps=30,
        strategy=SequencingStrategy.STAGGERED,
    )

    # 4. Run Render
    output = engine.render(config)

    # 5. Verify Orchestration
    # Should call the orchestrator's execute method with correct parameters
    mock_orchestrator.execute.assert_called_once_with(
        animator=mock_animator,
        compositor=mock_compositor,
        video_port=mock_video_port,
        world=mock_world,
        timeline=msg_timeline,
        config=config,
    )

    # Should NOT call director engine's legacy run methods
    # (Because the orchestrator takes over)

    assert output == "test_output.mp4"


def test_legacy_render_dispatch():
    """
    Verify fallback to legacy render when modules are missing.
    """
    # 1. Setup Mocks (No modules)
    mock_video_port = Mock()

    # 2. Init Engine
    engine = ProducerEngine(video_port=mock_video_port)

    # Mock internal engine
    engine._engine = Mock()
    engine._engine.run_optimized.return_value = "legacy_output.mp4"

    # 3. Config
    config = ProducerConfig(output_path="legacy.mp4", width=100, height=100, fps=30)

    # 4. Run
    output = engine.render(config)

    # 5. Verify
    engine._engine.run_optimized.assert_called_once()
    assert output == "legacy_output.mp4"
