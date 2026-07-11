"""Scripting DI container — wires all scripting module dependencies."""

from typing import Optional

from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.scripting.src.capabilities_layer_pipeline import (
    LayerPipeline,
)
from modules.scripting.src.capabilities_narrative_pipeline import (
    NarrativePipeline,
)
from modules.scripting.src.capabilities_timeline_pipeline import (
    TimelinePipeline,
)
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.scripting.src.infrastructure_psdtools_adapter import AdapterPsdTools
from modules.scripting.src.capabilities_output_pipeline import (
    OutputPipeline,
)
from modules.scripting.src.capabilities_validation import (
    ScriptingValidation,
)
from modules.scripting.src.surface_scripting_command import ScriptingCommand


class ScriptingContainer:
    """DI container for the scripting module.

    Wires infrastructure adapters, capability functions, agent orchestrator,
    and surface command into a cohesive unit.
    """

    def __init__(self, psd_adapter: Optional[PsdInputPort] = None):
        # Infrastructure
        self._psd_adapter = psd_adapter or AdapterPsdTools()

        # Capabilities (functions)
        self._classify_layer = LayerPipeline.classify_layer
        self._analyze_layer = LayerPipeline.analyze_layer
        self._plan_narrative = NarrativePipeline.plan_narrative_from_layers
        self._create_timeline = TimelinePipeline.create_timeline
        self._save_manifest = OutputPipeline.save_manifest
        self._validate_module = ScriptingValidation.validate_module

        # Agent orchestrator (aggregate facade) — wire all capability fns
        self._orchestrator = ScriptingAgent()
        self._orchestrator.wire(
            psd_input_port=self._psd_adapter,
            classify_fn=self._classify_layer,
            plan_narrative_fn=self._plan_narrative,
            create_timeline_fn=self._create_timeline,
            save_manifest_fn=self._save_manifest,
        )

        # Surface
        self._command = ScriptingCommand(self._orchestrator)

    @property
    def command(self) -> ScriptingCommand:
        return self._command

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def psd_adapter(self) -> PsdInputPort:
        return self._psd_adapter

    @property
    def classify_layer(self):
        return self._classify_layer

    @property
    def analyze_layer(self):
        return self._analyze_layer

    @property
    def plan_narrative(self):
        return self._plan_narrative

    @property
    def create_timeline(self):
        return self._create_timeline

    @property
    def save_manifest(self):
        return self._save_manifest

    @property
    def validate_module(self):
        return self._validate_module
