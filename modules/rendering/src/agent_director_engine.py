"""
Module: director_engine_module.py

Tujuan:
    Render config → Initialized encoding engine

Masalah:
    FFmpeg engine needs correct initialization with codec, CRF, preset, and pixel format

Solusi:
    Creates and configures the FFmpeg encoding engine from RenderConfig parameters
"""

from __future__ import annotations

from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._04_rendering._03_engines.gpu_initializer import (
    GpuInitializer,
)
from src.core._02_capabilities._04_rendering._03_engines.render_context_factory import (
    RenderContextFactory,
)
from src.core._02_capabilities._04_rendering._06_strategies.cpu_strategy_module import (
    CPURenderStrategy,
)
from src.core._02_capabilities._04_rendering._06_strategies.gpu_strategy_module import (
    GPURenderStrategy,
)
from src.core._02_capabilities._04_rendering._06_strategies.optimized_strategy_module import (
    OptimizedRenderStrategy,
)
from src.core._02_capabilities._04_rendering._07_services.validator import (
    PipelineValidationError,
    PreFlightValidator,
)

from ..rendering_protocol import (
    CameraEntity,
    CompositorPort,
    DomainEvent,
    EngineProgress,
    EngineState,
    FileSystemPort,
    GpuRendererPort,
    LoggerPort,
    NotificationPort,
    NullLogger,
    NullNotifier,
    RandomPort,
    RenderConfig,
    RendererPort,
    RenderStrategyProtocol,
    SequencingStrategy,
    TimelineEntity,
    TimePort,
    VideoPort,
    WorldEntity,
)
from ..rendering_protocol import PsdReaderPort as PsdPort

if TYPE_CHECKING:
    from ..rendering_protocol import MediaOutputPath, MediaOutputPort


# Legacy callback type (deprecated, use NotificationPort instead)
ProgressCallback = Callable[[EngineProgress], None]


def _DirectorEngine____init__(
    self,
    psd_port: PsdPort | None = None,
    renderer_port: RendererPort | None = None,
    video_port: VideoPort | None = None,
    gpu_renderer_port: GpuRendererPort | None = None,
    ui_renderer_factory: Callable[[], Any] | None = None,
    compositor_port: CompositorPort | None = None,
    cursor_overlay_adapter: Any | None = None,
    layer_compositor_adapter: Any | None = None,
    cpu_backend: Any | None = None,
    gpu_backend: Any | None = None,
    logger: LoggerPort | None = None,
    notifier: NotificationPort | None = None,
    time_port: TimePort | None = None,
    random_port: RandomPort | None = None,
    file_system_port: FileSystemPort | None = None,
    media_output_service: MediaOutputPort | None = None,
    validator: PreFlightValidator | None = None,
    animator_factory: Callable[[int, int], Any] | None = None,
    compositor_factory: Callable[[Any, Any], Any] | None = None,
    create_timeline_fn: Callable | None = None,
    execute_cpu_render_fn: Callable | None = None,
    execute_gpu_render_fn: Callable | None = None,
    iterate_layer_states_fn: Callable | None = None,
):
    self.psd_port = psd_port
    self.renderer_port = renderer_port
    self.video_port = video_port
    self.gpu_renderer_port = gpu_renderer_port
    self.ui_renderer_factory = ui_renderer_factory
    self.compositor_port = compositor_port
    self.cursor_overlay_adapter = cursor_overlay_adapter
    self.layer_compositor_adapter = layer_compositor_adapter
    self.cpu_backend = cpu_backend
    self.gpu_backend = gpu_backend
    self.logger = logger if logger is not None else NullLogger()
    self.notifier = notifier if notifier is not None else NullNotifier()
    self.time_port = time_port
    self.random_port = random_port
    self.file_system_port = file_system_port
    self.media_output_service = media_output_service
    self.validator = validator if validator is not None else PreFlightValidator()
    self.animator_factory = animator_factory
    self.compositor_factory = compositor_factory
    self.create_timeline_fn = create_timeline_fn
    self.execute_cpu_render_fn = execute_cpu_render_fn
    self.execute_gpu_render_fn = execute_gpu_render_fn
    self.iterate_layer_states_fn = iterate_layer_states_fn
    self.state: EngineState = EngineState.IDLE
    self.world: WorldEntity | None = None
    self.camera: CameraEntity = CameraEntity("mock_world")
    self.timeline: TimelineEntity | None = None
    self.media_path: MediaOutputPath | None = None
    self._progress_callback: ProgressCallback | None = None


def _DirectorEngine__set_progress_callback(self, callback: ProgressCallback) -> None:
    """Legacy method. Prefer using NotificationPort.subscribe() instead."""
    self._progress_callback = callback


def _DirectorEngine___emit(
    self, state: EngineState, frame: int, total: int, msg: str
) -> None:
    self.state = state
    self.notifier.publish(
        DomainEvent.RENDER_PROGRESS,
        {"state": state.value, "frame": frame, "total": total, "message": msg},
    )
    if self._progress_callback:
        self._progress_callback(EngineProgress(state, frame, total, msg))


def _DirectorEngine__load_project(self, psd_path: str) -> WorldEntity:
    if not self.psd_port:
        raise RuntimeError("PSD port missing")
    self.logger.info(f"Loading project: {psd_path}")
    self._emit(EngineState.LOADING, 0, 1, f"Loading {psd_path}")
    self.notifier.publish(DomainEvent.PROJECT_LOADED, {"path": psd_path})
    self.world = self.psd_port.load(psd_path)
    self.camera.calculate_pan_to(self.world.center)
    self.media_path = None
    self.logger.info(
        f"Project loaded: {len(list(self.world.scene.calculate_iterate_visible()))} layers"
    )
    self._emit(EngineState.IDLE, 1, 1, "Project loaded")
    return self.world


def _DirectorEngine__generate_timeline(
    self, strategy: SequencingStrategy = SequencingStrategy.STAGGERED
) -> TimelineEntity:
    if not self.world:
        raise RuntimeError("No world loaded")
    self.logger.info(f"Generating timeline with strategy: {strategy.value}")
    self._emit(EngineState.PLANNING, 0, 1, "Planning timeline")
    if not self.create_timeline_fn:
        raise RuntimeError("create_timeline_fn must be injected (Hexagonal Boundary)")
    layers = list(self.world.scene.calculate_iterate_visible())
    self.timeline = self.create_timeline_fn(layers, strategy)
    self.logger.info(f"Timeline generated: {len(self.timeline.actions)} actions")
    self.notifier.publish(
        DomainEvent.TIMELINE_GENERATED,
        {
            "action_count": len(self.timeline.actions),
            "duration": self.timeline.total_duration,
        },
    )
    self._emit(EngineState.IDLE, 1, 1, f"Timeline ready: {len(self.timeline.actions)}")
    return self.timeline


def _DirectorEngine___validate_preflight(self) -> None:
    """Run pre-flight validation and raise error if invalid."""
    report = self.validator.validate(self)
    if not report.is_valid:
        self.logger.error(report.summary())
        raise PipelineValidationError(report.summary())


def _DirectorEngine__run(self, config: RenderConfig) -> str:
    self._validate_preflight()
    if config.use_gpu:
        return self.run_gpu(config)
    self._ensure_media_path()
    if not self.world:
        raise RuntimeError("No world loaded")
    strategy = CPURenderStrategy(self.world)
    return self._execute_strategy(strategy, config)


def _DirectorEngine__run_optimized(self, config: RenderConfig) -> str:
    self._validate_preflight()
    self._ensure_media_path()
    if not self.world:
        raise RuntimeError("No world loaded")
    strategy = OptimizedRenderStrategy(self.world)
    return self._execute_strategy(strategy, config)


def _DirectorEngine__run_gpu(self, config: RenderConfig) -> str:
    self._validate_preflight()
    if not self.world:
        raise RuntimeError("No world loaded")
    strategy = GPURenderStrategy(self.world)
    initializer = GpuInitializer(
        self.gpu_renderer_port,
        self.ui_renderer_factory,
        self.compositor_port,
        self.logger,
        gpu_backend=self.gpu_backend,
        cursor_overlay_adapter=self.cursor_overlay_adapter,
        layer_compositor_adapter=self.layer_compositor_adapter,
    )
    initializer.initialize(strategy)
    self._ensure_media_path()
    return self._execute_strategy(strategy, config)


def _DirectorEngine___ensure_media_path(self) -> None:
    """Initialize MediaOutputPath if service is available.

    Note: This only retrieves the path, it does NOT create folders.
    Folder creation is the responsibility of the caller who sets up
    MediaOutputService (e.g., wired_producer or test setup).
    """
    if self.media_output_service and (not self.media_path):
        self.media_path = self.media_output_service.get_project(".")
        self.logger.info(f"Using media path: {self.media_path.project_root}")


def _DirectorEngine___execute_strategy(
    self, strategy: RenderStrategyProtocol, config: RenderConfig
) -> str:
    factory = RenderContextFactory(
        timeline=self.timeline,
        video_port=self.video_port,
        ui_renderer_factory=self.ui_renderer_factory,
        camera=self.camera,
        media_path=self.media_path,
        animator_factory=self.animator_factory,
        compositor_factory=self.compositor_factory,
        world=self.world,
        emit_fn=self._emit,
    )
    context = factory.create(config)
    exec_fn = (
        self.execute_gpu_render_fn if config.use_gpu else self.execute_cpu_render_fn
    )
    backend = self.gpu_backend if config.use_gpu else self.cpu_backend
    return strategy.execute(
        context,
        anim_controller_factory=self.animator_factory,
        compositor_factory=self.compositor_factory,
        execution_fn=exec_fn,
        backend=backend,
        cursor_overlay_adapter=self.cursor_overlay_adapter,
        layer_compositor_adapter=self.layer_compositor_adapter,
    )


def _DirectorEngine__reset(self) -> None:
    self.state = EngineState.IDLE
    self.world = None
    self.camera = CameraEntity("mock_world")
    self.timeline = None


def DirectorEngine(*args, **kwargs):
    """Factory compatibility wrapper replacing class `DirectorEngine`."""
    _obj = SimpleNamespace(_capability_name="DirectorEngine")
    setattr(
        _obj,
        "set_progress_callback",
        MethodType(_DirectorEngine__set_progress_callback, _obj),
    )
    setattr(_obj, "_emit", MethodType(_DirectorEngine___emit, _obj))
    setattr(_obj, "load_project", MethodType(_DirectorEngine__load_project, _obj))
    setattr(
        _obj, "generate_timeline", MethodType(_DirectorEngine__generate_timeline, _obj)
    )
    setattr(
        _obj,
        "_validate_preflight",
        MethodType(_DirectorEngine___validate_preflight, _obj),
    )
    setattr(_obj, "run", MethodType(_DirectorEngine__run, _obj))
    setattr(_obj, "run_optimized", MethodType(_DirectorEngine__run_optimized, _obj))
    setattr(_obj, "run_gpu", MethodType(_DirectorEngine__run_gpu, _obj))
    setattr(
        _obj,
        "_ensure_media_path",
        MethodType(_DirectorEngine___ensure_media_path, _obj),
    )
    setattr(
        _obj, "_execute_strategy", MethodType(_DirectorEngine___execute_strategy, _obj)
    )
    setattr(_obj, "reset", MethodType(_DirectorEngine__reset, _obj))
    _DirectorEngine____init__(_obj, *args, **kwargs)
    return _obj
