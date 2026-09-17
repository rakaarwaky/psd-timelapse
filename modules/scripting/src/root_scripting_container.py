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
from modules.scripting.src.capabilities_timeline_calculator import (
    CapabilitiesTimelineCalculator,
)
from modules.shared.src.common.utility_common_filesystem import ensure_base_dirs
from modules.shared.src.scripting.contract_layer_classifier_protocol import (
    LayerClassifierProtocol,
)
from modules.shared.src.scripting.contract_manifest_writer_protocol import (
    ManifestWriterProtocol,
)
from modules.shared.src.scripting.contract_psd_reader_protocol import PsdInputProtocol
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.contract_timeline_calculator_protocol import (
    TimelineCalculatorProtocol,
)


def build_scripting_orchestrator(
    psd_adapter: PsdInputProtocol,
    layer_classifier: LayerClassifierProtocol,
    timeline_calculator: TimelineCalculatorProtocol,
    manifest_writer: ManifestWriterProtocol,
) -> ScriptingAggregate:
    """Build the only production Scripting agent orchestrator."""
    return ScriptingOrchestrator(
        psd_adapter=psd_adapter,
        layer_classifier=layer_classifier,
        timeline_calculator=timeline_calculator,
        manifest_writer=manifest_writer,
    )


def build_scripting_feature() -> dict[str, object]:
    """Build the production Scripting dependency graph."""
    psd_adapter = CapabilitiesPsdToolsAdapter()
    manifest_writer = CapabilitiesScriptingManifestWriter()
    orchestrator = build_scripting_orchestrator(
        psd_adapter=psd_adapter,
        layer_classifier=CapabilitiesLayerClassifier(),
        timeline_calculator=CapabilitiesTimelineCalculator(),
        manifest_writer=manifest_writer,
    )
    return {
        "psd_adapter": psd_adapter,
        "manifest_writer": manifest_writer,
        "scripting_orchestrator": orchestrator,
    }


class ScriptingContainer:
    """Own the dependencies for the single Scripting main stream."""

    def __init__(self) -> None:
        ensure_base_dirs()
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
    def orchestrator(self) -> ScriptingAggregate:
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
