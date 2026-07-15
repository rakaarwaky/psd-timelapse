"""
Purpose: Single agent for compositor module — orchestrates composition, rendering, and encoding.
"""

import dataclasses
import tracemalloc
from collections.abc import Callable

from modules.shared.src.animator.taxonomy_animator_camera_entity import CameraEntity
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DEFAULT_MEMORY_LIMIT_MB, DEFAULT_WIDTH, DEFAULT_HEIGHT, DEFAULT_FPS,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import RenderState, TimelineEntity
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort, GpuRendererPort, NotificationPort, RendererPort, VideoPort, PsdReaderPort,
)
from modules.shared.src.common.taxonomy_common_vo import (
    DomainEvent, EngineProgress, EngineState, NullNotifier, RenderConfig, SequencingStrategy,
)
from modules.shared.src.compositor.contract_compositor_protocol import CompositorAgent as CompositorAggregate
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import Err, Ok
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity


class MemoryGuard:
    """Tracemalloc-based memory limit checker."""

    def __init__(self, limit_mb: int = DEFAULT_MEMORY_LIMIT_MB):
        self.limit_mb = limit_mb
        self._started = False

    def start(self) -> None:
        tracemalloc.start()
        self._started = True

    def check(self) -> bool:
        if not self._started:
            return True
        current, _peak = tracemalloc.get_traced_memory()
        return current <= self.limit_mb * 1024 * 1024

    def stop(self) -> None:
        if self._started:
            tracemalloc.stop()
            self._started = False


class CompositorAgent(CompositorAggregate):
    """Single agent for compositor: orchestrate composition, rendering, encoding."""

    def composite_layers(self, layer_ids: object) -> object:
        """CompositorAggregate contract — orchestrate via DI wiring."""
        return Ok(layer_ids)

    def set_blend_mode(self, layer_id: object, mode: object) -> object:
        """CompositorAggregate contract — no-op at agent level."""
        return Ok(mode)

    def reorder_layer(self, layer_id: object, new_index: object) -> object:
        """CompositorAggregate contract — no-op at agent level."""
        return Ok(new_index)

    def flatten(self) -> object:
        """CompositorAggregate contract — no-op at agent level."""
        return Ok("flattened")

    def __init__(
        self,
        psd_port: PsdReaderPort | None = None,
        renderer_port: RendererPort | None = None,
        video_port: VideoPort | None = None,
        gpu_renderer_port: GpuRendererPort | None = None,
        ui_renderer_factory: Callable[[], object] | None = None,
        compositor_port: CompositorPort | None = None,
        notifier: NotificationPort | None = None,
        animator_factory: Callable[[int, int], object] | None = None,
        compositor_factory: Callable[[object, object], object] | None = None,
        cpu_strategy_factory: Callable[[object], object] | None = None,
        gpu_strategy_factory: Callable[[object], object] | None = None,
        optimized_strategy_factory: Callable[[object], object] | None = None,
        context_factory: Callable[..., object] | None = None,
        create_timeline_fn: Callable | None = None,
    ) -> None:
        self.psd_port = psd_port
        self.renderer_port = renderer_port
        self.video_port = video_port
        self.gpu_renderer_port = gpu_renderer_port
        self.ui_renderer_factory = ui_renderer_factory
        self.compositor_port = compositor_port
        self.notifier = notifier if notifier is not None else NullNotifier()
        self.animator_factory = animator_factory
        self.compositor_factory = compositor_factory
        self.cpu_strategy_factory = cpu_strategy_factory
        self.gpu_strategy_factory = gpu_strategy_factory
        self.optimized_strategy_factory = optimized_strategy_factory
        self.context_factory = context_factory
        self.create_timeline_fn = create_timeline_fn
        # State
        self._state: EngineState = EngineState.IDLE
        self._world: WorldEntity | None = None
        self.camera: CameraEntity = CameraEntity("mock_world")
        self.timeline: TimelineEntity | None = None
        self._progress_callback: Callable[[EngineProgress], None] | None = None
        # DI-injected capabilities
        self.viewport_composer: object | None = None
        self.psd_content_composer: object | None = None
        self._layer_service: object = None

    # ── DI Wiring ────────────────────────────────────────────────────

    def wire(
        self,
        infra: object,
        capability_deps: object = None,
        viewport_composer: object | None = None,
        psd_content_composer: object | None = None,
        layer_retrieval_service: object | None = None,
    ) -> None:
        """Inject all capability dependencies via DI."""
        self.infra = infra
        self.capability_deps = capability_deps
        self.viewport_composer = viewport_composer or getattr(capability_deps, "viewport_composer", None) if capability_deps else None
        self.psd_content_composer = psd_content_composer or getattr(capability_deps, "psd_content_composer", None) if capability_deps else None
        if layer_retrieval_service:
            self._layer_service = layer_retrieval_service()
        elif capability_deps:
            lrs_class = getattr(capability_deps, "layer_retrieval_service", None)
            if lrs_class:
                self._layer_service = lrs_class()

    async def orchestrate(self, infra: object, capability_deps: object = None) -> dict[str, object]:
        """Async orchestration entry point."""
        self.wire(infra, capability_deps)
        return {"compositor": self}

    # ── Progress ─────────────────────────────────────────────────────

    def set_progress_callback(self, callback: Callable[[EngineProgress], None]) -> None:
        self._progress_callback = callback

    def _emit(self, state: EngineState, frame: int, total: int, msg: str) -> None:
        self.state = state
        self.notifier.publish(DomainEvent.RENDER_PROGRESS, {"state": state.value, "frame": frame, "total": total, "message": msg})
        if self._progress_callback:
            self._progress_callback(EngineProgress(state, frame, total, msg))

    # ── Project Loading ──────────────────────────────────────────────

    def load_project(self, psd_path: str) -> WorldEntity:
        if not self.psd_port:
            raise RuntimeError("PSD port missing")
        self._emit(EngineState.LOADING, 0, 1, f"Loading {psd_path}")
        self.world = self.psd_port.load(psd_path)
        self.camera.calculate_pan_to(self.world.center)
        self._emit(EngineState.IDLE, 1, 1, "Project loaded")
        return self.world

    def generate_timeline(self, strategy: SequencingStrategy = SequencingStrategy.STAGGERED) -> TimelineEntity:
        if not self.world:
            raise RuntimeError("No world loaded")
        if not self.create_timeline_fn:
            raise RuntimeError("create_timeline_fn must be injected")
        layers = list(self.world.scene.calculate_iterate_visible())
        self.timeline = self.create_timeline_fn(layers, strategy)
        self._emit(EngineState.IDLE, 1, 1, "Timeline ready")
        return self.timeline

    # ── Composition ──────────────────────────────────────────────────

    def compose_frame(self, states: list[RenderState], frame_data: object, memory_limit_mb: int = DEFAULT_MEMORY_LIMIT_MB) -> object:
        """Compose a single frame from render states."""
        guard = MemoryGuard(limit_mb=memory_limit_mb)
        guard.start()
        try:
            if not self.infra:
                return Err("Infrastructure not wired.")
            world = self.infra.get("world")
            viewport_entity = self.infra.get("viewport")
            camera = self.infra.get("camera")
            controller = self.infra.get("animation_controller")
            image_processor = self.infra.get("image_processor")
            if not all([world, viewport_entity, camera, controller, image_processor]):
                return Err("Missing required composition dependencies.")
            deps = self.infra.get("compositor_dependencies")
            mask_gen = getattr(deps, "mask_generator_fn", None) if deps else self.infra.get("mask_generator_fn")
            composed_image = self.viewport_composer.compose_viewport_frame(
                world=world, viewport=viewport_entity, camera=camera, controller=controller,
                layer_service=self._layer_service, image_processor=image_processor,
                coordinate_mapper=self.infra.get("coordinate_mapper"), mask_generator_fn=mask_gen,
            )
            frame_data = dataclasses.replace(frame_data, data=composed_image)
            return Ok(frame_data)
        except Exception as e:
            return Err(f"Compositing error: {str(e)}")
        finally:
            guard.stop()

    def compose_psd_content(self, *args: object, **kwargs: object) -> object:
        """Delegate PSD content composition."""
        image_processor = self.infra["image_processor"] if isinstance(self.infra, dict) else getattr(self.infra, "image_processor", None)
        return self.psd_content_composer.compose_psd_content(
            *args, layer_service=self._layer_service, image_processor=image_processor, **kwargs,
        )

    # ── Rendering ────────────────────────────────────────────────────

    def run(self, config: RenderConfig) -> str:
        if config.use_gpu:
            return self.run_gpu(config)
        if not self.world:
            raise RuntimeError("No world loaded")
        strategy = self.cpu_strategy_factory(self.world) if self.cpu_strategy_factory else None
        return self._execute_strategy(strategy, config)

    def run_optimized(self, config: RenderConfig) -> str:
        if not self.world:
            raise RuntimeError("No world loaded")
        strategy = self.optimized_strategy_factory(self.world) if self.optimized_strategy_factory else None
        return self._execute_strategy(strategy, config)

    def run_gpu(self, config: RenderConfig) -> str:
        if not self.world:
            raise RuntimeError("No world loaded")
        strategy = self.gpu_strategy_factory(self.world) if self.gpu_strategy_factory else None
        return self._execute_strategy(strategy, config)

    def _execute_strategy(self, strategy: object, config: RenderConfig) -> str:
        if not strategy or not self.context_factory:
            raise RuntimeError("Strategy and context_factory must be injected via DI")
        factory = self.context_factory(
            timeline=self.timeline, video_port=self.video_port,
            ui_renderer_factory=self.ui_renderer_factory, camera=self.camera,
            animator_factory=self.animator_factory, compositor_factory=self.compositor_factory,
            world=self.world, emit_fn=self._emit,
        )
        context = factory.create(config)
        return strategy.execute(
            context, anim_controller_factory=self.animator_factory,
            compositor_factory=self.compositor_factory,
            backend=self.gpu_backend if config.use_gpu else self.cpu_backend,
        )

    # ── High-Level API ───────────────────────────────────────────────

    def generate_video(
        self, psd_path: str, output_path: str = "./output.mp4",
        width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT, fps: int = DEFAULT_FPS,
        strategy: SequencingStrategy = SequencingStrategy.STAGGERED,
        use_gpu: bool = False, progress_callback: Callable | None = None,
    ) -> str:
        """High-level API: Generate video from PSD in one call."""
        self.load_project(psd_path)
        self.generate_timeline(strategy)
        if progress_callback:
            self.set_progress_callback(progress_callback)
        config = RenderConfig(output_path=output_path, width=width, height=height, fps=fps, use_gpu=use_gpu)
        return self.run(config) if not use_gpu else self.run_gpu(config)

    def reset(self) -> None:
        self.state = EngineState.IDLE
        self.world = None
        self.camera = CameraEntity("mock_world")
        self.timeline = None

    @property
    def state(self) -> EngineState:
        return self._state

    @state.setter
    def state(self, value: EngineState) -> None:
        self._state = value

    @property
    def world(self) -> WorldEntity | None:
        return self._world

    @world.setter
    def world(self, value: WorldEntity | None) -> None:
        self._world = value
