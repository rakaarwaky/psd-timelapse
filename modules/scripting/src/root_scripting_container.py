"""Scripting DI container — wires all scripting module dependencies."""

from typing import Optional

from .agent_scripting_orchestrator import ScriptingAgent
from .capabilities_layer_classifier import classify_layer
from .capabilities_layer_analyzer import analyze_layer
from .capabilities_narrative_planner import plan_narrative_from_layers
from .capabilities_timeline_generator import create_timeline
from .contract_psd_reader_port import PsdInputPort
from .infrastructure_psdtools_adapter import AdapterPsdTools
from .capabilities_manifest import save_manifest
from .surface_scripting_command import ScriptingCommand


class ScriptingContainer:
    """DI container for the scripting module.

    Wires infrastructure adapters, capability functions, agent orchestrator,
    and surface command into a cohesive unit.
    """

    def __init__(self, psd_adapter: Optional[PsdInputPort] = None):
        # Infrastructure
        self._psd_adapter = psd_adapter or AdapterPsdTools()

        # Capabilities (functions)
        self._classify_layer = classify_layer
        self._analyze_layer = analyze_layer
        self._plan_narrative = plan_narrative_from_layers
        self._create_timeline = create_timeline
        self._save_manifest = save_manifest

        # Agent orchestrator
        self._orchestrator = ScriptingAgent()
        self._orchestrator.wire(psd_input_port=self._psd_adapter)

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
