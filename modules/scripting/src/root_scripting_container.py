"""Dependency wiring for the single Scripting main-stream pipeline."""

from collections.abc import Callable

from modules.scripting.src.agent_scripting_orchestrator import ScriptingOrchestrator
from modules.scripting.src.capabilities_layer_classifier import (
    CapabilitiesLayerClassifier,
)
from modules.scripting.src.capabilities_psdtools_adapter import (
    CapabilitiesPsdToolsAdapter,
)
from modules.scripting.src.capabilities_scripting_manifest_writer import (
    CapabilitiesScriptingManifestWriter,
)
from modules.scripting.src.capabilities_scripting_protocol import ScriptingCapability
from modules.scripting.src.capabilities_timeline_calculator import (
    CapabilitiesTimelineCalculator,
)
from modules.scripting.src.contract_layer_classifier_protocol import (
    ILayerClassifierProtocol,
)
from modules.scripting.src.contract_psd_reader_protocol import IPsdInputProtocol
from modules.scripting.src.contract_scripting_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.scripting.src.contract_timeline_calculator_protocol import (
    ITimelineCalculatorProtocol,
)


def build_scripting_orchestrator(
    psd_adapter: IPsdInputProtocol,
    layer_classifier: ILayerClassifierProtocol,
    timeline_calculator: ITimelineCalculatorProtocol,
    manifest_writer: IManifestWriterProtocol,
) -> ScriptingOrchestrator:
    """Build the only production Scripting agent orchestrator."""
    capability = ScriptingCapability(
        psd_adapter=psd_adapter,
        layer_classifier=layer_classifier,
        timeline_calculator=timeline_calculator,
        manifest_writer=manifest_writer,
    )
    return ScriptingOrchestrator(
        psd_adapter=psd_adapter,
        layer_classifier=layer_classifier,
        timeline_calculator=timeline_calculator,
        manifest_writer=manifest_writer,
        capability=capability,
    )


class ScriptingContainer:
    """Own the dependencies for the single Scripting main stream."""

    def __init__(self) -> None:
        self._psd_adapter = CapabilitiesPsdToolsAdapter()
        self._layer_classifier = CapabilitiesLayerClassifier()
        self._timeline_calculator = CapabilitiesTimelineCalculator()
        self._manifest_writer = CapabilitiesScriptingManifestWriter()
        self._orchestrator = build_scripting_orchestrator(
            psd_adapter=self._psd_adapter,
            layer_classifier=self._layer_classifier,
            timeline_calculator=self._timeline_calculator,
            manifest_writer=self._manifest_writer,
        )

    @property
    def orchestrator(self) -> ScriptingOrchestrator:
        """Return the only Scripting agent."""
        return self._orchestrator

    @property
    def psd_adapter(self) -> CapabilitiesPsdToolsAdapter:
        """Return the PSD input adapter used by the main stream."""
        return self._psd_adapter

    @property
    def manifest_writer(self) -> CapabilitiesScriptingManifestWriter:
        """Return the manifest writer used by the main stream."""
        return self._manifest_writer

    @property
    def classify_layer(self) -> Callable[..., object]:
        """Return the active single-layer classification capability."""
        return self._layer_classifier.classify_layer

    @property
    def create_scripting_manifest(self) -> Callable[..., object]:
        """Return the active manifest persistence operation."""
        return self._manifest_writer.create_scripting_manifest
