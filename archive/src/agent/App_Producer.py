"""
Module: src/bootstrap/_01_development/_03_interface/App_Producer.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

# Config from _01_value_objects
from src.core._01_taxonomy._01_value_objects._10_config import (
    EngineProgress,
    EngineState,
    ProducerConfig,
    RenderConfig,
)

# Import entities
from src.core._01_taxonomy._03_aggregates._00_world import WorldAggregate
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.renderer_port import (
    RendererPort,
)

# Import ports from _05_contracts
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdReaderPort as PsdPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import VideoPort

# Import protocols
from src.core._01_taxonomy._05_contracts._03_protocols.animator_protocol import (
    AnimatorProtocol,
)

# Import from role modules
from src.core._02_capabilities._01_scripting import (
    SequencingStrategy,
    TimelineEntity,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    ImageProcessorProtocol as CompositorProtocol,
)

# Import extracted functions
from src.core._02_capabilities._04_rendering._05_logic.run_orchestrated_render import (
    run_orchestrated_render,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import ValidationReport

# New Orchestrator Imports (FLAT)
from .App_Director import DirectorEngine


class ProducerEngine:
    """
    Central orchestrator that coordinates all 5-role modules.

    Provides a high-level API for the timelapse generation workflow.
    """

    def __init__(  # noqa: PLR0913
        self,
        psd_port: PsdPort | None = None,
        renderer_port: RendererPort | None = None,
        video_port: VideoPort | None = None,
        ui_renderer_factory: Callable[[], Any] | None = None,
        gpu_renderer_port: GpuRendererPort | None = None,
        compositor_port: CompositorPort | None = None,
        animator_factory: Callable[[int, int], Any] | None = None,
        compositor_factory: Callable[[Any, Any], Any] | None = None,
        animator: AnimatorProtocol | None = None,
        compositor: CompositorProtocol | None = None,
    ):
        """Initialize orchestrator with optional port implementations."""
        self._video_port = video_port
        self._animator = animator
        self._compositor = compositor

        self._engine = DirectorEngine(
            psd_port=psd_port,
            renderer_port=renderer_port,
            video_port=video_port,
            ui_renderer_factory=ui_renderer_factory,
            gpu_renderer_port=gpu_renderer_port,
            compositor_port=compositor_port,
            animator_factory=animator_factory,
            compositor_factory=compositor_factory,
        )

    def load_psd(self, psd_path: str) -> WorldAggregate:
        """Load a PSD file and return the world entity."""
        return self._engine.load_project(psd_path)

    def load_project(self, psd_path: str) -> WorldAggregate:
        """Alias for adapter compatibility."""
        return self.load_psd(psd_path)

    def generate_timeline(
        self, strategy: SequencingStrategy = SequencingStrategy.STAGGERED
    ) -> TimelineEntity:
        """Generate animation timeline."""
        return self._engine.generate_timeline(strategy)

    def set_progress_callback(self, callback: Callable[[EngineProgress], None]) -> None:
        """Set callback for progress updates."""
        self._engine.set_progress_callback(callback)

    def run(self, config: RenderConfig) -> str:
        """Execute render with RenderConfig (Adapter compatibility)."""
        if config.use_gpu:
            return self._engine.run_gpu(config)
        return self._engine.run_optimized(config)

    def run_optimized(self, config: RenderConfig) -> str:
        """Delegate to director engine (CPU)."""
        return self._engine.run_optimized(config)

    def run_gpu(self, config: RenderConfig) -> str:
        """Delegate to director engine (GPU)."""
        return self._engine.run_gpu(config)

    def render(self, config: ProducerConfig) -> str:
        """Execute full render pipeline."""
        if self._animator and self._compositor and self._video_port:
            return self._dispatch_orchestrated_render(config)
        return self._dispatch_legacy_render(config)

    def validate_preflight(self) -> ValidationReport:  # type: ignore[name-defined]
        """Run pre-flight checks and return report (without raising error)."""
        return self._engine.validator.validate(self._engine)

    def _dispatch_orchestrated_render(self, config: ProducerConfig) -> str:
        """Dispatch to orchestrated render when protocols are provided."""
        world = self.world
        timeline = self._engine.timeline

        if not world or not timeline:
            raise RuntimeError(
                "World or Timeline not loaded. Call load_psd() and generate_timeline() first."
            )

        return run_orchestrated_render(
            animator=self._animator,
            compositor=self._compositor,
            video_port=self._video_port,
            world=world,
            timeline=timeline,
            config=config,
        )

    def _dispatch_legacy_render(self, config: ProducerConfig) -> str:
        """Fallback to DirectorEngine for legacy render."""
        render_config = RenderConfig(
            output_path=config.output_path,
            width=config.width,
            height=config.height,
            fps=config.fps,
            strategy=config.strategy,
        )
        if config.use_gpu:
            return self._engine.run_gpu(render_config)
        return self._engine.run_optimized(render_config)

    def generate_video(  # noqa: PLR0913
        self,
        psd_path: str,
        output_path: str = "./output.mp4",
        width: int = 1080,
        height: int = 1920,
        fps: int = 30,
        strategy: SequencingStrategy = SequencingStrategy.STAGGERED,
        use_gpu: bool = False,
        progress_callback: Callable[[EngineProgress], None] | None = None,
    ) -> str:
        """High-level API: Generate video from PSD in one call."""
        self.load_psd(psd_path)
        self.generate_timeline(strategy)

        if progress_callback:
            self.set_progress_callback(progress_callback)

        config = ProducerConfig(
            output_path=output_path,
            width=width,
            height=height,
            fps=fps,
            strategy=strategy,
            use_gpu=use_gpu,
        )
        return self.render(config)

    @property
    def state(self) -> EngineState:
        """Get current engine state."""
        return self._engine.state

    @property
    def world(self) -> WorldAggregate | None:
        """Get loaded world entity."""
        return self._engine.world
