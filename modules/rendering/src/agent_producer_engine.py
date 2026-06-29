"""
Module: producer_engine.py

Tujuan:
    Frame source → Frame production engine that feeds the pipeline

Masalah:
    Frames must be produced at consistent rate with back-pressure when encoder is slow

Solusi:
    Frame producer engine with configurable buffer size, back-pressure, and progress emission
"""

from __future__ import annotations

from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import Any

# New Orchestrator Imports (FLAT)
from src.core._02_capabilities._04_rendering._03_engines.director_engine_module import (
    DirectorEngine,
)

# Import entities
# Import from role modules
# Import extracted functions
# Import ports
from ..rendering_protocol import (
    AnimatorProtocol,
    CompositorPort,
    CompositorProtocol,
    EngineProgress,
    EngineState,
    GpuRendererPort,
    ProducerConfig,
    RenderConfig,
    RendererPort,
    RenderOrchestratorPort,
    SequencingStrategy,
    TimelineEntity,
    ValidationReport,
    VideoPort,
    WorldEntity,
)
from ..rendering_protocol import (
    PsdReaderPort as PsdPort,
)


def _ProducerEngine____init__(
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
    render_orchestrator: RenderOrchestratorPort | None = None,
    **kwargs,
):
    """Initialize orchestrator with optional port implementations."""
    self._video_port = video_port
    self._animator = animator
    self._compositor = compositor
    self._render_orchestrator = render_orchestrator
    self._engine = DirectorEngine(
        psd_port=psd_port,
        renderer_port=renderer_port,
        video_port=video_port,
        ui_renderer_factory=ui_renderer_factory,
        gpu_renderer_port=gpu_renderer_port,
        compositor_port=compositor_port,
        animator_factory=animator_factory,
        compositor_factory=compositor_factory,
        **kwargs,
    )


def _ProducerEngine__load_psd(self, psd_path: str) -> WorldEntity:
    """Load a PSD file and return the world entity."""
    return self._engine.load_project(psd_path)


def _ProducerEngine__load_project(self, psd_path: str) -> WorldEntity:
    """Alias for adapter compatibility."""
    return self.load_psd(psd_path)


def _ProducerEngine__generate_timeline(
    self, strategy: SequencingStrategy = SequencingStrategy.STAGGERED
) -> TimelineEntity:
    """Generate animation timeline."""
    return self._engine.generate_timeline(strategy)


def _ProducerEngine__set_progress_callback(
    self, callback: Callable[[EngineProgress], None]
) -> None:
    """Set callback for progress updates."""
    self._engine.set_progress_callback(callback)


def _ProducerEngine__run(self, config: RenderConfig) -> str:
    """Execute render with RenderConfig (Adapter compatibility)."""
    if config.use_gpu:
        return self._engine.run_gpu(config)
    return self._engine.run_optimized(config)


def _ProducerEngine__run_optimized(self, config: RenderConfig) -> str:
    """Delegate to director engine (CPU)."""
    return self._engine.run_optimized(config)


def _ProducerEngine__run_gpu(self, config: RenderConfig) -> str:
    """Delegate to director engine (GPU)."""
    return self._engine.run_gpu(config)


def _ProducerEngine__render(self, config: ProducerConfig) -> str:
    """Execute full render pipeline."""
    if self._animator and self._compositor and self._video_port:
        return self._dispatch_orchestrated_render(config)
    return self._dispatch_legacy_render(config)


def _ProducerEngine__validate_preflight(self) -> ValidationReport:
    """Run pre-flight checks and return report (without raising error)."""
    return self._engine.validator.validate(self._engine)


def _ProducerEngine___dispatch_orchestrated_render(self, config: ProducerConfig) -> str:
    """Dispatch to orchestrated render when protocols are provided."""
    world = self.world
    timeline = self._engine.timeline
    if not world or not timeline:
        raise RuntimeError(
            "World or Timeline not loaded. Call load_psd() and generate_timeline() first."
        )
    return self._render_orchestrator.execute(
        animator=self._animator,
        compositor=self._compositor,
        video_port=self._video_port,
        world=world,
        timeline=timeline,
        config=config,
    )


def _ProducerEngine___dispatch_legacy_render(self, config: ProducerConfig) -> str:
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


def _ProducerEngine__generate_video(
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


def _ProducerEngine__state(self) -> EngineState:
    """Get current engine state."""
    return self._engine.state


def _ProducerEngine__world(self) -> WorldEntity | None:
    """Get loaded world entity."""
    return self._engine.world


def ProducerEngine(*args, **kwargs):
    """Factory compatibility wrapper replacing class `ProducerEngine`."""
    _obj = SimpleNamespace(_capability_name="ProducerEngine")
    setattr(_obj, "load_psd", MethodType(_ProducerEngine__load_psd, _obj))
    setattr(_obj, "load_project", MethodType(_ProducerEngine__load_project, _obj))
    setattr(
        _obj, "generate_timeline", MethodType(_ProducerEngine__generate_timeline, _obj)
    )
    setattr(
        _obj,
        "set_progress_callback",
        MethodType(_ProducerEngine__set_progress_callback, _obj),
    )
    setattr(_obj, "run", MethodType(_ProducerEngine__run, _obj))
    setattr(_obj, "run_optimized", MethodType(_ProducerEngine__run_optimized, _obj))
    setattr(_obj, "run_gpu", MethodType(_ProducerEngine__run_gpu, _obj))
    setattr(_obj, "render", MethodType(_ProducerEngine__render, _obj))
    setattr(
        _obj,
        "validate_preflight",
        MethodType(_ProducerEngine__validate_preflight, _obj),
    )
    setattr(
        _obj,
        "_dispatch_orchestrated_render",
        MethodType(_ProducerEngine___dispatch_orchestrated_render, _obj),
    )
    setattr(
        _obj,
        "_dispatch_legacy_render",
        MethodType(_ProducerEngine___dispatch_legacy_render, _obj),
    )
    setattr(_obj, "generate_video", MethodType(_ProducerEngine__generate_video, _obj))
    _ProducerEngine____init__(_obj, *args, **kwargs)
    setattr(_obj, "state", _ProducerEngine__state(_obj))
    setattr(_obj, "world", _ProducerEngine__world(_obj))
    return _obj
