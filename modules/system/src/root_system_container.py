"""Composition root for the local P0 System controller."""

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemConfigurationProtocol,
    SystemEvidenceProtocol,
    SystemProgressProtocol,
    SystemWorkspaceProtocol,
)
from modules.system.src.agent_system_orchestrator import SystemOrchestrator
from modules.system.src.capabilities_system_configuration import (
    CapabilitiesSystemConfiguration,
)
from modules.system.src.capabilities_system_evidence import CapabilitiesSystemEvidence
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline
from modules.system.src.capabilities_system_progress import CapabilitiesSystemProgress
from modules.system.src.capabilities_system_workspace import CapabilitiesSystemWorkspace


class SystemContainer:
    """Wire the local System controller and its P0 pipeline dependencies."""

    def __init__(
        self,
        config_path: FilePath | None = None,
        configuration: SystemConfigurationProtocol | None = None,
        workspace: SystemWorkspaceProtocol | None = None,
        progress: SystemProgressProtocol | None = None,
        evidence: SystemEvidenceProtocol | None = None,
        pipeline: SystemPipelineProtocol | None = None,
    ) -> None:
        self._configuration = configuration or CapabilitiesSystemConfiguration(
            config_path
        )
        self._workspace = workspace or CapabilitiesSystemWorkspace()
        self._progress = progress or CapabilitiesSystemProgress()
        self._evidence = evidence or CapabilitiesSystemEvidence()
        if pipeline is None:
            config = self._configuration.load()
            render_config = PsdToMp4Config(
                width=config.output_size.width,
                height=config.output_size.height,
                crf=config.crf.value,
                preset=config.preset.value,
                codec=config.codec.value,
            )
            compositor = CompositorContainer(config=render_config)
            renderer = RendererContainer()
            self._pipeline: SystemPipelineProtocol = CapabilitiesSystemPipeline(
                compositor.orchestrator,
                renderer.orchestrator,
                render_config=render_config,
            )
        else:
            self._pipeline = pipeline
        self._orchestrator = SystemOrchestrator(
            configuration=self._configuration,
            workspace=self._workspace,
            progress=self._progress,
            evidence=self._evidence,
            pipeline=self._pipeline,
        )
        if not isinstance(self._orchestrator, SystemAggregate):
            raise TypeError("SystemOrchestrator must implement SystemAggregate")

    @property
    def orchestrator(self) -> SystemOrchestrator:
        """Return the System controller aggregate."""
        return self._orchestrator

    @property
    def configuration(self) -> SystemConfigurationProtocol:
        """Return the typed configuration capability."""
        return self._configuration

    @property
    def workspace(self) -> SystemWorkspaceProtocol:
        """Return the local workspace capability."""
        return self._workspace

    @property
    def progress(self) -> SystemProgressProtocol:
        """Return the monotonic progress capability."""
        return self._progress

    @property
    def evidence(self) -> SystemEvidenceProtocol:
        """Return the structured evidence capability."""
        return self._evidence

    @property
    def pipeline(self) -> SystemPipelineProtocol:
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
