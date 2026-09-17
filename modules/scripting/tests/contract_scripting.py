"""Contract tests for the single Scripting main-stream pipeline."""

import unittest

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


class TestActiveScriptingContracts(unittest.TestCase):
    """Verify that active implementations satisfy only required contracts."""

    def test_orchestrator_is_the_single_scripting_agent(self):
        self.assertTrue(issubclass(ScriptingOrchestrator, ScriptingAggregate))
        self.assertEqual(ScriptingOrchestrator.__name__, "ScriptingOrchestrator")

    def test_active_capabilities_implement_contracts(self):
        self.assertTrue(
            issubclass(CapabilitiesLayerClassifier, LayerClassifierProtocol)
        )
        self.assertTrue(
            issubclass(CapabilitiesTimelineCalculator, TimelineCalculatorProtocol)
        )
        self.assertTrue(issubclass(CapabilitiesPsdToolsAdapter, PsdInputProtocol))
        self.assertTrue(
            issubclass(CapabilitiesScriptingManifestWriter, ManifestWriterProtocol)
        )

    def test_layer_pipeline_surface_is_minimal(self):
        public_names = {
            name
            for name in dir(CapabilitiesLayerClassifier)
            if not name.startswith("_")
        }
        self.assertEqual(public_names, {"classify_layer", "resolve_source_direction"})

    def test_orchestrator_surface_contains_one_pipeline(self):
        for name in (
            "parse_psd",
            "validate_psd",
            "classify_layers",
            "generate_timeline",
            "generate_manifest",
            "orchestrate",
        ):
            self.assertTrue(hasattr(ScriptingOrchestrator, name))
        self.assertFalse(hasattr(ScriptingOrchestrator, "create_timeline"))
        self.assertFalse(hasattr(ScriptingOrchestrator, "plan_timeline"))


if __name__ == "__main__":
    unittest.main()
