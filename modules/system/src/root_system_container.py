"""Composition root for the local P0 System controller."""

from collections.abc import Callable

from modules.shared.src.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PsdToMp4Config,
)
from modules.system.src.agent_system_orchestrator import SystemOrchestrator
from modules.system.src.capabilities_system_configuration import (
    CapabilitiesSystemConfiguration,
)
from modules.system.src.capabilities_system_evidence import CapabilitiesSystemEvidence
from modules.system.src.capabilities_system_logging import CapabilitiesSystemLogging
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline
from modules.system.src.capabilities_system_progress import CapabilitiesSystemProgress
from modules.system.src.capabilities_system_workspace import CapabilitiesSystemWorkspace
from modules.system.src.contract_system_aggregate import ISystemAggregate
from modules.system.src.contract_system_protocol import (
    ISystemConfigurationProtocol,
    ISystemEvidenceProtocol,
    ISystemPipelineProtocol,
    ISystemProgressProtocol,
    ISystemWorkspaceProtocol,
)
from modules.system.src.taxonomy_system_vo import (
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


class _DeferredPipeline(ISystemPipelineProtocol):
    """Build the real pipeline when a run first reaches the Compositor.

    The controller stores this stand-in at composition time so constructing the
    container (and therefore every state-only command — ``job status``, ``job
    config``, ``init``) never pays for ``CompositorContainer``/``RendererContainer``,
    which load native OpenGL/FFmpeg-backed machinery. The factory runs on the
    first ``active``/``render``/``cancel`` and its result is reused when the
    request does not select a different raster backend, so a render that does
    happen wires the pipeline exactly once per backend choice (WP-06 6.9).
    """

    def __init__(self, factory: Callable[[str | None], ISystemPipelineProtocol]) -> None:
        self._factory = factory
        self._built: ISystemPipelineProtocol | None = None
        self._built_backend: str | None = None

    def _resolve(self, raster_backend: str | None = None) -> ISystemPipelineProtocol:
        if self._built is None or self._built_backend != raster_backend:
            self._built = self._factory(raster_backend)
            self._built_backend = raster_backend
        return self._built

    @property
    def active(self) -> bool:
        return self._built is not None and self._built.active

    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        return self._resolve(request.raster_backend).render(
            run_id, request, progress_callback
        )

    def cancel(self) -> ToggleVO:
        if self._built is None:
            return ToggleVO(value=False)
        return self._built.cancel()


class SystemContainer:
    """Wire the local System controller and its P0 pipeline dependencies."""

    def __init__(
        self,
        config_path: FilePath | None = None,
        configuration: ISystemConfigurationProtocol | None = None,
        workspace: ISystemWorkspaceProtocol | None = None,
        progress: ISystemProgressProtocol | None = None,
        evidence: ISystemEvidenceProtocol | None = None,
        pipeline: ISystemPipelineProtocol | None = None,
        *,
        raster_backend: str | None = None,
    ) -> None:
        self._configuration = configuration or CapabilitiesSystemConfiguration(
            config_path
        )
        self._workspace = workspace or CapabilitiesSystemWorkspace()
        self._progress = progress or CapabilitiesSystemProgress()
        # The logging port is the one capability the root hands to another
        # capability: capabilities may not import each other (AES201), so the
        # evidence writer receives the app logger instead of reaching for it.
        self._logging = CapabilitiesSystemLogging()
        self._evidence = evidence or CapabilitiesSystemEvidence(self._logging)
        if pipeline is None:
            pipeline = _DeferredPipeline(self._build_default_pipeline)
        self._pipeline = pipeline
        self._orchestrator = SystemOrchestrator(
            configuration=self._configuration,
            workspace=self._workspace,
            progress=self._progress,
            evidence=self._evidence,
            pipeline=self._pipeline,
        )
        # Per-instance cache for Compositor/Renderer container classes (replaces module
        # globals CompositorContainer / RendererContainer). Each SystemContainer gets its
        # own cache so in-process tests and multiple containers do not share mutable state.
        self._compositor_container: type | None = None
        self._renderer_container: type | None = None
        self._raster_backend = raster_backend
        # The aggregate typing is enforced by the constructor signature
        # and mypy; no runtime guard needed.
        _ = ISystemAggregate

    def _build_default_pipeline(self, raster_backend: str | None = None) -> ISystemPipelineProtocol:
        """Compose the Compositor and Renderer containers for one real render.

        Compositor and Renderer are imported inside the method: their import
        chains pull in the renderer package ``__init__`` (which loads the GPU
        blend/FBO value objects) and OpenGL, so a headless host crashes at
        import time. Deferring the import means state-only commands
        (``job status``, ``system status``, ``--help``) never pay for it.
        """
        if self._compositor_container is None:
            from modules.compositor.src.root_compositor_container import (
                CompositorContainer as _CompositorContainer,
            )
            self._compositor_container = _CompositorContainer
        if self._renderer_container is None:
            from modules.renderer.src.root_renderer_container import (
                RendererContainer as _RendererContainer,
            )
            self._renderer_container = _RendererContainer

        config = self._configuration.load()
        render_config = PsdToMp4Config(
            width=config.output_size.width,
            height=config.output_size.height,
            preset=config.preset.value,
        )
        compositor = self._compositor_container(config=render_config)
        effective_backend = raster_backend if raster_backend is not None else self._raster_backend
        renderer = self._renderer_container(raster_backend=effective_backend)
        return CapabilitiesSystemPipeline(
            compositor.orchestrator,
            renderer.orchestrator,
            render_config=render_config,
        )

    @property
    def orchestrator(self) -> SystemOrchestrator:
        """Return the System controller aggregate."""
        return self._orchestrator

    @property
    def configuration(self) -> ISystemConfigurationProtocol:
        """Return the typed configuration capability."""
        return self._configuration

    @property
    def workspace(self) -> ISystemWorkspaceProtocol:
        """Return the local workspace capability."""
        return self._workspace

    @property
    def progress(self) -> ISystemProgressProtocol:
        """Return the monotonic progress capability."""
        return self._progress

    @property
    def evidence(self) -> ISystemEvidenceProtocol:
        """Return the structured evidence capability."""
        return self._evidence

    @property
    def pipeline(self) -> ISystemPipelineProtocol:
        """Return the Compositor pipeline adapter."""
        return self._pipeline


def build_system_feature(
    config_path: FilePath | None = None,
) -> dict[str, object]:
    """Build the local System feature graph for an application entrypoint."""
    container = SystemContainer(config_path=config_path)
    return {
        "system_orchestrator": container.orchestrator,
        "container": container,
    }


__all__ = ["SystemContainer", "build_system_feature"]
