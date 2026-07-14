"""Scripting DI container — wires all scripting module dependencies."""

from typing import Optional

from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.scripting.src.capabilities_layer_pipeline import (
    LayerPipeline,
)
from modules.scripting.src.capabilities_timeline_pipeline import (
    TimelinePipeline,
)
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.common.taxonomy_xdg_paths import XDGPaths
from modules.scripting.src.infrastructure_psdtools_adapter import AdapterPsdTools
from modules.scripting.src.infrastructure_scripting_manifest_writer import (
    AdapterScriptingManifestWriter,
)
from modules.scripting.src.capabilities_psd_validator import (
    ScriptingValidation,
)
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand


class ScriptingContainer:
    """DI container for the scripting module.

    Wires infrastructure adapters, capability functions, agent orchestrator,
    and surface command into a cohesive unit.
    Uses XDG Base Directory Specification for Linux compliance.
    """

    def __init__(self, psd_adapter: Optional[PsdInputPort] = None):
        # Ensure XDG directories exist
        XDGPaths.ensure_dirs()

        # Infrastructure
        self._psd_adapter = psd_adapter or AdapterPsdTools()
        self._manifest_writer = AdapterScriptingManifestWriter()

        # Capabilities (functions)
        self._classify_layer = LayerPipeline.classify_layer
        self._analyze_layer = LayerPipeline.analyze_layer
        self._calculate_duration = LayerPipeline.calculate_duration
        self._resolve_source_direction = LayerPipeline.resolve_source_direction
        self._adjust_motion_for_reveal = LayerPipeline.adjust_motion_for_reveal
        # Coordinator callback for timeline creation
        def create_timeline_callback(layers, config=None):
            return TimelinePipeline.create_timeline(
                layers=layers,
                classify_fn=self._classify_layer,
                config=config,
                calculate_duration_fn=self._calculate_duration,
            )

        self._create_timeline = create_timeline_callback
        self._validate_module = ScriptingValidation.validate_module
        self._validate_psd_layers = ScriptingValidation.validate_psd_layers
        self._validate_psd_integrity = ScriptingValidation.validate_psd_integrity
        self._verify_plan_integrity = ScriptingValidation.verify_plan_integrity

        # Coordinator callback for manifest saving (Infrastructure)
        # Uses XDG data directory as default: ~/.local/share/psd-timelapse/
        def save_manifest_callback(
            timeline,
            output_path: Optional[str] = None,
            layer_names: Optional[dict] = None,
            psd_path: Optional[str] = None,
        ) -> str:
            from modules.shared.src.common.taxonomy_common_vo import FilePath
            manifest = self._manifest_writer.generate_manifest(
                timeline,
                layer_names=layer_names,
                psd_path=psd_path,
            )
            path = FilePath(value=output_path) if output_path else None
            return self._manifest_writer.save_manifest(
                manifest,
                path,
                psd_path=psd_path,
            )

        self._save_manifest = save_manifest_callback

        # Agent orchestrator (aggregate facade) — wire all capability fns
        self._orchestrator = ScriptingAgent()
        self._orchestrator.wire(
            psd_input_port=self._psd_adapter,
            classify_fn=self._classify_layer,
            calculate_duration_fn=self._calculate_duration,
            create_timeline_fn=self._create_timeline,
            save_manifest_fn=self._save_manifest,
            validate_psd_layers_fn=self._validate_psd_layers,
            validate_psd_integrity_fn=self._validate_psd_integrity,
            verify_plan_integrity_fn=self._verify_plan_integrity,
            resolve_source_direction_fn=self._resolve_source_direction,
            adjust_motion_for_reveal_fn=self._adjust_motion_for_reveal,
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
    def create_timeline(self):
        return self._create_timeline

    @property
    def save_manifest(self):
        return self._save_manifest

    @property
    def validate_module(self):
        return self._validate_module

    @property
    def validate_psd_layers(self):
        return self._validate_psd_layers

    @property
    def validate_psd_integrity(self):
        return self._validate_psd_integrity

    @property
    def verify_plan_integrity(self):
        return self._verify_plan_integrity
