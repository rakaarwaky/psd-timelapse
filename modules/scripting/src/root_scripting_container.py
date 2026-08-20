"""Dependency wiring for the single Scripting main-stream pipeline."""

from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.scripting.src.agent_scripting_orchestrator import ScriptingOrchestrator
from modules.scripting.src.capabilities_layer_classifier import LayerClassifier
from modules.scripting.src.capabilities_psdtools_adapter import AdapterPsdTools
from modules.scripting.src.capabilities_scripting_manifest_writer import (
    AdapterScriptingManifestWriter,
)
from modules.scripting.src.capabilities_timeline_calculator import TimelineCalculator
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate


def build_scripting_orchestrator(
    psd_port: AdapterPsdTools,
    layer_classifier: LayerClassifier,
    timeline_calculator: TimelineCalculator,
    manifest_writer: AdapterScriptingManifestWriter,
) -> ScriptingAggregate:
    """Build the only production Scripting agent orchestrator."""
    return ScriptingOrchestrator(
        psd_port=psd_port,
        layer_classifier=layer_classifier,
        timeline_calculator=timeline_calculator,
        manifest_writer=manifest_writer,
    )


def build_scripting_feature() -> dict[str, object]:
    """Build the production Scripting dependency graph."""
    psd_port = AdapterPsdTools()
    manifest_writer = AdapterScriptingManifestWriter()
    orchestrator = build_scripting_orchestrator(
        psd_port=psd_port,
        layer_classifier=LayerClassifier(),
        timeline_calculator=TimelineCalculator(),
        manifest_writer=manifest_writer,
    )
    return {
        "psd_port": psd_port,
        "manifest_writer": manifest_writer,
        "scripting_orchestrator": orchestrator,
    }


class ScriptingContainer:
    """Own the dependencies for the single Scripting main stream."""

    def __init__(self) -> None:
        XDGPaths.ensure_dirs()
        self._psd_port = AdapterPsdTools()
        self._layer_classifier = LayerClassifier()
        self._timeline_calculator = TimelineCalculator()
        self._manifest_writer = AdapterScriptingManifestWriter()
        self._orchestrator = build_scripting_orchestrator(
            psd_port=self._psd_port,
            layer_classifier=self._layer_classifier,
            timeline_calculator=self._timeline_calculator,
            manifest_writer=self._manifest_writer,
        )
        self._command = ScriptingCommand(self._orchestrator)

    @property
    def orchestrator(self) -> ScriptingOrchestrator:
        """Return the only Scripting agent."""
        return self._orchestrator

    @property
    def psd_port(self) -> AdapterPsdTools:
        """Return the PSD input adapter used by the main stream."""
        return self._psd_port

    @property
    def psd_adapter(self) -> AdapterPsdTools:
        """Return the PSD adapter for compatibility with the root controller."""
        return self._psd_port

    @property
    def manifest_writer(self) -> AdapterScriptingManifestWriter:
        """Return the manifest writer used by the main stream."""
        return self._manifest_writer

    @property
    def classify_layer(self):
        """Return the active single-layer classification capability."""
        return self._layer_classifier.classify_layer

    @property
    def save_manifest(self):
        """Return the active manifest persistence operation."""
        return self._manifest_writer.save_manifest

    @property
    def command(self) -> ScriptingCommand:
        """Return the thin CLI surface over the main orchestrator."""
        return self._command
