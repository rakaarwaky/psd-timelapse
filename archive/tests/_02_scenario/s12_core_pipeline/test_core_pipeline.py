"""
Tujuan:
    Verifikasi integrasi pipa inti (Scripting -> Animator -> Compositor -> Rendering).
Masalah:
    Pipa data antar capability seringkali menjadi titik lemah (misal: format manifest tidak cocok).
Solusi:
    Scenario test yang menjalankan workflow lengkap dari PSD parsing hingga render loop
    menggunakan mock infrastructure untuk isolasi core logic.
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core._01_taxonomy._01_value_objects._00_primitives.identifiers import AssetId
from core._02_capabilities._01_scripting.scripting_agent import ScriptingAgent
from core._02_capabilities._03_compositor.compositor_agent import CompositorAgent
from core._02_capabilities._04_rendering.rendering_agent import RenderingAgent


def test_cross_capability_render_pipeline():
    """
    Scenario:
    1. Scripting parsing PSD to AnimationPlan
    2. Conversion to RenderManifest
    3. RenderingAgent executing render loop with Compositor
    """

    async def run_scenario():
        # 1. Setup Capabilities
        scripting = ScriptingAgent()
        compositor = CompositorAgent()
        rendering = RenderingAgent()

        # 2. Setup Infrastructure Mocks
        psd_port = MagicMock()
        psd_port.get_psd_info.return_value = {"has_layers": True, "layer_count": 2}
        layer1 = MagicMock(name="BG", id="L1")
        layer1.bounds.width = 1920
        layer1.bounds.height = 1080
        layer1.center.x = 960
        layer1.center.y = 540

        layer2 = MagicMock(name="Layer1", id="L2")
        layer2.bounds.width = 500
        layer2.bounds.height = 500
        layer2.center.x = 250
        layer2.center.y = 250

        psd_port.load_psd.return_value = [layer1, layer2]

        video_port = MagicMock()
        backend = MagicMock()  # Mock for FFmpeg backend

        infra = SimpleNamespace(
            psd_input_port=psd_port,
            video_port=video_port,
            backend=backend,
            gpu_renderer=rendering,
        )

        # 3. Wiring
        animator_factory = MagicMock()
        anim_controller = MagicMock()
        animator_factory.return_value = anim_controller

        # RenderingAgent expects these in capability_deps
        capability_deps = SimpleNamespace(
            animator_factory=animator_factory, compositor_factory=lambda: compositor
        )

        scripting.wire(infra, capability_deps)
        compositor.wire(infra, capability_deps)
        rendering.wire(infra, capability_deps)

        # Step 1: Scripting (PSD -> TimelineEntity -> RenderManifest)
        psd_id = AssetId("test_pipeline_psd")

        _analysis = scripting.analyze_layers(psd_id)
        plan = scripting.plan_timeline(psd_id)

        assert plan is not None
        assert plan.duration.seconds > 0

        # Step 2: Generate Manifest (Agent level)
        with patch(
            "src.core._02_capabilities._01_scripting._03_generation.generate_manifest.generate_manifest"
        ) as mock_gen:
            from core._01_taxonomy._01_value_objects._07_manifest.render_manifest_value import (
                RenderManifest,
            )

            mock_gen.return_value = RenderManifest(
                total_frames=60, fps=30, canvas_size=(1920, 1080)
            )

            manifest = scripting.generate_manifest(plan)
            assert manifest.total_frames == 60

        # Step 3: Rendering (Manifest -> Video)
        timeline = MagicMock()
        timeline.duration_frames = 5
        timeline.fps = 30
        timeline.scene.calculate_iterate_visible.return_value = []

        # Use the new get_composition_pipeline export
        comp_pipeline = compositor.get_composition_pipeline()

        with patch(
            "core._02_capabilities._04_rendering.rendering_agent.pipelines.PipelineManager"
        ) as mock_pm_class:
            mock_pm = MagicMock()
            # Simulate frame iteration (yielding 5 frames)
            mock_pm.iterate_frames.return_value = [(i, MagicMock()) for i in range(5)]
            mock_pm_class.return_value = mock_pm

            # We need to ensure RenderingAgent can find the backend in infra
            rendering.infra = infra
            rendering.animator_factory = animator_factory
            rendering.compositor_factory = lambda: compositor

            result = await rendering.run_render_loop(
                timeline=timeline,
                compositor=comp_pipeline,
                layer_provider=lambda x: None,
            )

            assert result.is_ok
            assert video_port.add_frame.call_count == 5

            # Verify PipelineManager was initialized with our compositor
            args, kwargs = mock_pm.iterate_frames.call_args
            assert kwargs["compositor"] == comp_pipeline

    asyncio.run(run_scenario())
