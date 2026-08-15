"""
Purpose: DI container that wires all scripting module dependencies together.
"""

from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.scripting.src.infrastructure_psdtools_adapter import AdapterPsdTools
from modules.scripting.src.infrastructure_scripting_manifest_writer import (
    AdapterScriptingManifestWriter,
)
from modules.scripting.src.capabilities_psd_validator import ScriptingValidation
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
from modules.scripting.src.capabilities_timeline_pipeline import TimelinePipeline
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


class ScriptingContainer:
    """DI container for the scripting module.

    Wires infrastructure adapters and capability protocols
    into the ScriptingAgent pipeline manager.
    """

    def __init__(self):
        XDGPaths.ensure_dirs()

        # Infrastructure (ports)
        self._psd_port = AdapterPsdTools()
        self._manifest_writer = AdapterScriptingManifestWriter()

        # Capabilities (protocols)
        self._validator = ScriptingValidation
        self._layer_pipeline = LayerPipeline
        self._timeline = TimelinePipeline

        # Agent orchestrator — wire all protocols
        self._orchestrator = ScriptingAgent()
        self._orchestrator.wire(
            psd_port=self._psd_port,
            validator=self._validator,
            layer_pipeline=self._layer_pipeline,
            timeline=self._timeline,
            manifest_writer=self._manifest_writer,
        )
        self._command = ScriptingCommand(self._orchestrator)

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def psd_port(self):
        return self._psd_port

    @property
    def manifest_writer(self):
        return self._manifest_writer

    @property
    def psd_adapter(self):
        return self._psd_port

    @property
    def classify_layer(self):
        return self._layer_pipeline.classify_layer

    @property
    def create_timeline(self):
        return self._timeline.build

    @property
    def save_manifest(self):
        return self._manifest_writer.save_manifest

    @property
    def command(self):
        return self._command
