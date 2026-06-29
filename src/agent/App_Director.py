"""
Module: src/bootstrap/_01_development/_03_interface/App_Director.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from src.bootstrap._02_production._01_governance.audit_logger import audit_logger

# Config from _01_value_objects
from src.core._01_taxonomy._01_value_objects._10_config import (
    EngineProgress,
    EngineState,
    RenderConfig,
)
from src.core._01_taxonomy._02_entities._04_camera import CameraEntity
from src.core._01_taxonomy._03_aggregates._00_world import (
    WorldAggregate as WorldEntity,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.render_strategy_protocol import (
    RenderStrategyProtocol,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.renderer_port import (
    RendererPort,
)

# Ports from _05_contracts
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdReaderPort as PsdPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import VideoPort
from src.core._01_taxonomy._05_contracts._01_ports.storage.file_system_port import (
    FileSystemPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import (
    LoggerPort,
    NullLogger,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import (
    DomainEvent,
    NotificationPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.random_port import RandomPort
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import TimePort
from src.core._02_capabilities._01_scripting import (
    SequencingStrategy,
    TimelineEntity,
    create_timeline,
)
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
from src.core._02_capabilities._05_system.null_notifier import NullNotifier

if TYPE_CHECKING:
    from domain.orchestrator.output.media_output_service import (
        MediaOutputService,  # type: ignore[import-not-found]
    )

    from src.core._01_taxonomy._01_value_objects._10_config.media_output_path import (
        MediaOutputPath,
    )


# Legacy callback type (deprecated, use NotificationPort instead)
ProgressCallback = Callable[[EngineProgress], None]


@dataclass
class DirectorEngine:
    # === Required Ports ===
    psd_port: PsdPort | None = None
    renderer_port: RendererPort | None = None
    video_port: VideoPort | None = None
    gpu_renderer_port: GpuRendererPort | None = None
    ui_renderer_factory: Callable[[], Any] | None = None
    compositor_port: CompositorPort | None = None

    # === New Hexagonal Ports ===
    logger: LoggerPort = field(default_factory=NullLogger)
    notifier: NotificationPort = field(default_factory=NullNotifier)
    time_port: TimePort | None = None
    random_port: RandomPort | None = None
    file_system_port: FileSystemPort | None = None

    # === Services ===
    media_output_service: MediaOutputService | None = None
    validator: PreFlightValidator = field(default_factory=PreFlightValidator)
    animator_factory: Callable[[int, int], Any] | None = None
    compositor_factory: Callable[[Any, Any], Any] | None = None

    # === Internal State ===
    state: EngineState = field(default=EngineState.IDLE, init=False)
    world: WorldEntity | None = field(default=None, init=False)
    camera: CameraEntity = field(default_factory=CameraEntity, init=False)
    timeline: TimelineEntity | None = field(default=None, init=False)
    media_path: MediaOutputPath | None = field(default=None, init=False)
    _progress_callback: ProgressCallback | None = field(default=None, init=False)

    def set_progress_callback(self, callback: ProgressCallback) -> None:
        """Legacy method. Prefer using NotificationPort.subscribe() instead."""
        self._progress_callback = callback

    def _emit(self, state: EngineState, frame: int, total: int, msg: str) -> None:
        self.state = state
        self.notifier.publish(
            DomainEvent.RENDER_PROGRESS,
            {"state": state.value, "frame": frame, "total": total, "message": msg},
        )
        if self._progress_callback:
            self._progress_callback(EngineProgress(state, frame, total, msg))

    def load_project(self, psd_path: str) -> WorldEntity:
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

    def generate_timeline(
        self, strategy: SequencingStrategy = SequencingStrategy.STAGGERED
    ) -> TimelineEntity:
        if not self.world:
            raise RuntimeError("No world loaded")

        self.logger.info(f"Generating timeline with strategy: {strategy.value}")
        self._emit(EngineState.PLANNING, 0, 1, "Planning timeline")

        layers = list(self.world.scene.calculate_iterate_visible())
        self.timeline = create_timeline(layers, strategy)

        self.logger.info(f"Timeline generated: {len(self.timeline.actions)} actions")
        self.notifier.publish(
            DomainEvent.TIMELINE_GENERATED,
            {
                "action_count": len(self.timeline.actions),
                "duration": self.timeline.total_duration,
            },
        )
        self._emit(
            EngineState.IDLE, 1, 1, f"Timeline ready: {len(self.timeline.actions)}"
        )
        return self.timeline

    def _validate_preflight(self) -> None:
        """Run pre-flight validation and raise error if invalid."""
        report = self.validator.validate(self)
        if not report.is_valid:
            self.logger.error(report.summary())
            raise PipelineValidationError(report.summary())

    def run(self, config: RenderConfig) -> str:
        self._validate_preflight()

        strategy_name = "GPU" if config.use_gpu else "CPU"
        audit_logger.log(
            action="RENDER_STRATEGY_SELECTED",
            actor="DirectorEngine",
            resource=f"RenderConfig(w={config.width}, h={config.height})",
            metadata={"strategy": strategy_name, "use_gpu": config.use_gpu},
        )

        if config.use_gpu:
            return self.run_gpu(config)

        self._ensure_media_path()
        if not self.world:
            raise RuntimeError("No world loaded")
        strategy = CPURenderStrategy(self.world)
        return self._execute_strategy(strategy, config)

    def run_optimized(self, config: RenderConfig) -> str:
        self._validate_preflight()
        self._ensure_media_path()
        if not self.world:
            raise RuntimeError("No world loaded")
        strategy = OptimizedRenderStrategy(self.world)
        return self._execute_strategy(strategy, config)

    def run_gpu(self, config: RenderConfig) -> str:
        self._validate_preflight()
        if not self.world:
            raise RuntimeError("No world loaded")

        strategy = GPURenderStrategy(self.world)

        initializer = GpuInitializer(
            self.gpu_renderer_port,
            self.ui_renderer_factory,
            self.compositor_port,
            self.logger,
        )
        initializer.initialize(strategy)

        self._ensure_media_path()
        return self._execute_strategy(strategy, config)

    def _ensure_media_path(self) -> None:
        """Initialize MediaOutputPath if service is available.

        Note: This only retrieves the path, it does NOT create folders.
        Folder creation is the responsibility of the caller who sets up
        MediaOutputService (e.g., wired_producer or test setup).
        """
        if self.media_output_service and not self.media_path:
            # Session = Project: use "." as project_id (no subfolder)
            # Only get the path reference, do not create folders here
            self.media_path = self.media_output_service.get_project(".")
            self.logger.info(f"Using media path: {self.media_path.project_root}")

    def _execute_strategy(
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
        return strategy.execute(context)

    def reset(self) -> None:
        self.state = EngineState.IDLE
        self.world = None
        self.camera = CameraEntity()
        self.timeline = None
