"""
Module: app_orchestrator.py

Tujuan:
    Composition Root, Manajer Lifecycle, dan Pipeline Executor aplikasi utama.

Masalah:
    Koordinasi antara inisialisasi infrastruktur, wiring capability,
    eksekusi pipeline PSD→Video, dan manajemen shutdown yang graceful
    sangat kompleks jika tersebar di banyak tempat.

Solusi:
    AppOrchestrator menyediakan satu titik kendali untuk startup sequence,
    resolusi dependensi antar layer, eksekusi pipeline end-to-end,
    dan penutupan sumber daya yang aman.

Pipeline Micro-Steps Mapping:

    [SCRIPTING]  Step 1-3: Load PSD, Classify, Plan Narrative
    [ANIMATOR]   Step 4-5: Transform Timeline, Setup Easing & Paths
    [COMPOSITOR] Step 6:   Prepare Composition Bridge
    [RENDERING]  Step 7-11: Init Hardware, Pre-render Check, Render Loop
    [SYSTEM]     Step 12:  Generate Manifest & Cleanup
"""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional, Tuple

from src.bootstrap._00_foundation.capability_wiring import (
    create_capability_dependencies,
)
from src.bootstrap._00_foundation.infra_initializer import (
    initialize_infrastructure,
    shutdown_infrastructure,
)

# Production Grade Components
from src.bootstrap._02_production._02_telemetry.metrics_collector import (
    metrics_collector,
)
from src.bootstrap._02_production._03_modes.mode_selector import mode_selector

# Import Capability Agents
from src.core._02_capabilities._01_scripting.scripting_agent import ScriptingAgent
from src.core._02_capabilities._02_animator.animator_agent import AnimatorAgent
from src.core._02_capabilities._03_compositor.compositor_agent import CompositorAgent
from src.core._02_capabilities._04_rendering.rendering_agent import RenderingAgent
from src.core._02_capabilities._05_system.system_agent import SystemAgent
from src.infrastructure._01_platform._01_config.Config_Loader import config
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    LogEvent,
    logger,
)

# ============================================================
# Pipeline Step Definitions
# ============================================================


class PipelineStepName(Enum):
    """Seluruh micro-steps dalam pipeline PSD → Video."""

    # Scripting Phase
    LOAD_AND_VALIDATE_PSD = "1_load_psd"
    CLASSIFY_LAYERS = "2_classify_layers"
    PLAN_NARRATIVE_AND_SEGMENTS = "3_plan_narrative"

    # Animator Phase
    TRANSFORM_TIMELINE_AGGREGATE = "4_transform_timeline"
    SETUP_EASING_AND_PATHS = "5_setup_easing"

    # Preparation Phase (Compositor & Rendering)
    PREPARE_COMPOSITION_BRIDGE = "6_prepare_compositor"
    INITIALIZE_HARDWARE_PORTS = "7_init_hardware"
    EXECUTE_PRE_RENDER_VALIDATION = "8_pre_render_check"

    # Execution Phase (Render Loop)
    ANIMATOR_STATE_UPDATE = "9_animator_update"
    LAYER_COMPOSITION_AND_BLEND = "10_layer_composition"
    FRAME_ENCODING_STREAM = "11_frame_encoding"

    # Finalization Phase
    GENERATE_MANIFEST_AND_CLEANUP = "12_manifest_cleanup"


@dataclass
class StepResult:
    """Hasil dari macro/micro pipeline step."""

    step: PipelineStepName
    success: bool
    data: Any = None
    error: str = ""
    duration_seconds: float = 0.0


@dataclass
class PipelineResult:
    """Hasil akhir dari seluruh pipeline."""

    success: bool
    output_path: str = ""
    steps: list[StepResult] = field(default_factory=list)
    total_duration_seconds: float = 0.0
    error: str = ""


# ============================================================
# App Orchestrator
# ============================================================


class AppOrchestrator:
    """
    Coordinates the full application lifecycle and pipeline execution.
    Acts as the composition root, orchestrator, and pipeline executor.
    """

    def __init__(self, config=config, mode_selector=mode_selector, logger=logger):
        self.infra = None
        self.capabilities = {}
        self._orchestrators = []
        self.metrics = metrics_collector
        self.mode = mode_selector
        self.config = config
        self.logger = logger

    async def startup(self):
        """
        Full Application Startup Sequence.
        """
        # 0. Gate: Validate Configuration
        self.config.validate_or_die()

        logger.info(
            f"🎆 Application Starting Up ({self.mode.mode.value})...",
            extra={"event": LogEvent.SYSTEM_STARTUP},
        )

        # 1. Infrastructure First
        self.infra = await initialize_infrastructure()

        # 2. Wire Capabilities (Bootstrap Level)
        capability_deps = create_capability_dependencies(self.infra)

        # 3. Filter Orchestrators based on Mode
        enabled_caps = self.mode.get_enabled_capabilities()

        # Order matters!
        all_orch = {
            "system": SystemAgent(),
            "scripting": ScriptingAgent(),
            "animator": AnimatorAgent(),
            "compositor": CompositorAgent(),
            "rendering": RenderingAgent(),
        }

        self._orchestrators = [
            all_orch[name] for name in enabled_caps if name in all_orch
        ]

        logger.info(
            f"🎬 Starting {len(self._orchestrators)} Capability Orchestrators...",
            extra={"event": LogEvent.SYSTEM_STARTUP},
        )

        for orch in self._orchestrators:
            name = getattr(orch, "_capability_name", orch.__class__.__name__)
            logger.info(
                f"🎭 Orchestrating {name}...", extra={"event": LogEvent.SYSTEM_INFO}
            )

            try:
                results = await orch.orchestrate(
                    self.infra, capability_deps=capability_deps
                )

                if results:
                    self.capabilities.update(results)

                logger.info(f"✅ {name} ready", extra={"event": LogEvent.SYSTEM_INFO})
            except Exception as e:
                logger.error(
                    f"❌ Failed to orchestrate {name}",
                    extra={"event": LogEvent.SYSTEM_ERROR, "error": str(e)},
                    exc_info=True,
                )

        logger.info("✨ Application Ready", extra={"event": LogEvent.SYSTEM_STARTUP})
        return self

    def get_capability(self, name: str) -> Any:
        """
        Get an initialized capability by name with mapping for common names.
        """
        # 1. Flattened search
        if name in self.capabilities:
            return self.capabilities[name]

        # 2. Keyed search with mapping
        target = name.replace("_agent", "").lower()

        for group_name, group in self.capabilities.items():
            if not isinstance(group, dict):
                continue

            if "protocols" in group and isinstance(group["protocols"], dict):
                proto = group["protocols"]
                if "agent" in proto:
                    agent = proto["agent"]
                    identity = getattr(
                        agent, "_capability_name", agent.__class__.__name__
                    ).lower()
                    if target in identity or target in group_name.lower():
                        return agent

            if "agent" in group:
                agent = group["agent"]
                identity = getattr(
                    agent, "_capability_name", agent.__class__.__name__
                ).lower()
                if (
                    target in identity
                    or target in group_name.lower()
                    or target in repr(agent).lower()
                ):
                    return agent

        return None

    # ============================================================
    # Pipeline Execution (formerly MasterPipeline)
    # ============================================================

    async def execute_pipeline(
        self,
        psd_id: str,
        resolution: Tuple[int, int] = (1080, 1920),
        time_limit_seconds: Optional[float] = None,
        progress_callback: Optional[
            Callable[[PipelineStepName, int, str], None]
        ] = None,
        **kwargs,
    ) -> PipelineResult:
        """Eksekusi seluruh pipeline integrasi PSD → Video."""
        start_time = time.time()
        steps: list[StepResult] = []

        scripting = self.get_capability("scripting")
        animator = self.get_capability("animator")
        compositor = self.get_capability("compositor")
        rendering = self.get_capability("rendering")

        missing = [
            name
            for name, cap in [
                ("scripting", scripting),
                ("animator", animator),
                ("compositor", compositor),
                ("rendering", rendering),
            ]
            if cap is None
        ]
        if missing:
            return PipelineResult(
                success=False,
                error=f"Missing capabilities: {', '.join(missing)}",
                total_duration_seconds=time.time() - start_time,
            )

        try:
            # ── PHASE 1: SCRIPTING (Steps 1-3) ──
            self._notify_pipeline(
                progress_callback,
                PipelineStepName.LOAD_AND_VALIDATE_PSD,
                0,
                "Phase 1: Parsing PSD and Planning Narrative...",
            )

            step1_start = time.time()
            timeline_plan = scripting.parse_psd_to_script(
                psd_id,
                progress_callback=kwargs.get("scripting_progress_callback"),
            )
            steps.append(
                StepResult(
                    step=PipelineStepName.PLAN_NARRATIVE_AND_SEGMENTS,
                    success=True,
                    data=timeline_plan,
                    duration_seconds=time.time() - step1_start,
                )
            )

            # ── PHASE 2: ANIMATOR (Steps 4-5) ──
            self._notify_pipeline(
                progress_callback,
                PipelineStepName.TRANSFORM_TIMELINE_AGGREGATE,
                20,
                "Phase 2: Calculating Timeline and Math Paths...",
            )

            step2_start = time.time()
            timeline = animator.calculate_timeline(
                plan=timeline_plan,
                world_id=kwargs.get("world_id", f"world_{psd_id}"),
            )
            steps.append(
                StepResult(
                    step=PipelineStepName.SETUP_EASING_AND_PATHS,
                    success=True,
                    data=timeline,
                    duration_seconds=time.time() - step2_start,
                )
            )

            # ── PHASE 3: COMPOSITOR (Step 6) ──
            self._notify_pipeline(
                progress_callback,
                PipelineStepName.PREPARE_COMPOSITION_BRIDGE,
                40,
                "Phase 3: Binding Composition Adapters...",
            )

            step3_start = time.time()
            composition_pipeline = compositor.get_composition_pipeline()
            steps.append(
                StepResult(
                    step=PipelineStepName.PREPARE_COMPOSITION_BRIDGE,
                    success=True,
                    data=composition_pipeline,
                    duration_seconds=time.time() - step3_start,
                )
            )

            # ── PHASE 4: RENDER LOOP (Steps 7-11) ──
            self._notify_pipeline(
                progress_callback,
                PipelineStepName.EXECUTE_PRE_RENDER_VALIDATION,
                50,
                "Phase 4: Initiating core Render Loop...",
            )

            step4_start = time.time()
            layer_provider = kwargs.get("layer_provider", lambda x: None)

            render_result = await rendering.run_render_loop(
                timeline=timeline,
                compositor=composition_pipeline,
                layer_provider=layer_provider,
                resolution=resolution,
                progress_callback=kwargs.get("render_progress_callback"),
                time_limit_seconds=time_limit_seconds,
            )

            if render_result.is_ok:
                stats = render_result.value
                steps.append(
                    StepResult(
                        step=PipelineStepName.FRAME_ENCODING_STREAM,
                        success=True,
                        data=stats,
                        duration_seconds=time.time() - step4_start,
                    )
                )
            else:
                error_msg = render_result.error
                steps.append(
                    StepResult(
                        step=PipelineStepName.FRAME_ENCODING_STREAM,
                        success=False,
                        error=error_msg,
                        duration_seconds=time.time() - step4_start,
                    )
                )
                return PipelineResult(
                    success=False,
                    steps=steps,
                    total_duration_seconds=time.time() - start_time,
                    error=f"Render loop failed: {error_msg}",
                )

            # ── PHASE 5: FINALIZE (Step 12) ──
            self._notify_pipeline(
                progress_callback,
                PipelineStepName.GENERATE_MANIFEST_AND_CLEANUP,
                95,
                "Phase 5: Generating Manifest and Cleanup...",
            )

            step5_start = time.time()
            output_path = kwargs.get("output_path", "output.mp4")

            output_spec = kwargs.get("output_spec")
            if output_spec and hasattr(rendering, "save_output_manifest"):
                rendering.save_output_manifest(
                    output_spec=output_spec,
                    stats=stats,
                    timeline=timeline,
                )

            steps.append(
                StepResult(
                    step=PipelineStepName.GENERATE_MANIFEST_AND_CLEANUP,
                    success=True,
                    data={"output_path": output_path},
                    duration_seconds=time.time() - step5_start,
                )
            )

            # ── PIPELINE COMPLETE ──
            total_duration = time.time() - start_time
            self._notify_pipeline(
                progress_callback,
                PipelineStepName.GENERATE_MANIFEST_AND_CLEANUP,
                100,
                "Pipeline integration complete.",
            )

            return PipelineResult(
                success=True,
                output_path=output_path,
                steps=steps,
                total_duration_seconds=total_duration,
            )

        except Exception as e:
            total_duration = time.time() - start_time
            return PipelineResult(
                success=False,
                steps=steps,
                total_duration_seconds=total_duration,
                error=str(e),
            )

    # ============================================================
    # Shutdown
    # ============================================================

    async def shutdown(self):
        """
        Full Application Shutdown Sequence.
        """
        logger.info(
            "🌬️ Application Shutting Down...", extra={"event": LogEvent.SYSTEM_SHUTDOWN}
        )

        # 0. Pre-shutdown Check: Active Jobs
        rendering = self.get_capability("rendering")
        if rendering and hasattr(rendering, "get_render_loop_state"):
            state = rendering.get_render_loop_state()
            if state.is_running:
                logger.warning(
                    "⚠️ Active render job detected during shutdown! Initiating graceful cancellation...",
                    extra={
                        "event": LogEvent.SYSTEM_WARNING,
                        "frames_processed": state.frames_processed,
                    },
                )
                rendering.cancel_render_loop()

                import asyncio

                for _ in range(10):
                    if not rendering.get_render_loop_state().is_running:
                        break
                    await asyncio.sleep(0.5)
                else:
                    logger.error(
                        "❌ Render job failed to stop gracefully. Forcing shutdown.",
                        extra={"event": LogEvent.SYSTEM_ERROR},
                    )

        # 1. Shutdown Capabilities (Reverse Order)
        for orch in reversed(self._orchestrators):
            try:
                await orch.shutdown()
            except Exception as e:
                logger.error(f"Error shutting down {orch.__class__.__name__}: {e}")

        # 2. Shutdown Infrastructure
        if self.infra:
            await shutdown_infrastructure(self.infra)

        logger.info("👋 Application Offline", extra={"event": LogEvent.SYSTEM_SHUTDOWN})

    def is_ready(self) -> bool:
        """
        Check if the application is fully ready to accept traffic.
        """
        if not self.infra:
            return False

        required = ["system", "scripting", "animator", "compositor", "rendering"]
        for req in required:
            if not self.get_capability(req):
                return False

        return True

    # ============================================================
    # Internal Helpers
    # ============================================================

    @staticmethod
    def _notify_pipeline(
        callback: Optional[Callable], step: PipelineStepName, percent: int, message: str
    ) -> None:
        """Report pipeline progress to callback."""
        if callback:
            callback(step, percent, message)


# Singleton App Orchestrator
app_orchestrator = AppOrchestrator()
