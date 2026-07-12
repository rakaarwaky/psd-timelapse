"""Contract tests for scripting module protocols.

Verifies that capability classes properly implement their required protocols.
Test IDs: CT-01 to CT-04 from FRD §10.5.
"""

import unittest
from abc import ABC

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol
from modules.shared.src.scripting.contract_timeline_builder_protocol import TimelineBuilderProtocol
from modules.shared.src.scripting.contract_psd_validator_protocol import PsdValidatorProtocol
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort

from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
from modules.scripting.src.capabilities_timeline_pipeline import TimelinePipeline
from modules.scripting.src.capabilities_psd_validator import ScriptingValidation
from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent


class TestProtocolCompliance(unittest.TestCase):
    """CT-01 to CT-04: Verify protocol implementations."""

    def test_ct01_layer_pipeline_implements_protocol(self):
        """CT-01: LayerPipeline must implement LayerPipelineProtocol."""
        self.assertTrue(issubclass(LayerPipeline, LayerPipelineProtocol))

    def test_ct02_timeline_pipeline_implements_builder_protocol(self):
        """CT-02: TimelinePipeline must implement TimelineBuilderProtocol."""
        self.assertTrue(issubclass(TimelinePipeline, TimelineBuilderProtocol))

    def test_ct03_scripting_validation_implements_validator_protocol(self):
        """CT-03: ScriptingValidation must implement PsdValidatorProtocol."""
        self.assertTrue(issubclass(ScriptingValidation, PsdValidatorProtocol))

    def test_ct04_scripting_agent_implements_aggregate(self):
        """CT-04: ScriptingAgent must implement ScriptingAggregate."""
        self.assertTrue(issubclass(ScriptingAgent, ScriptingAggregate))

    def test_ct05_layer_pipeline_has_required_methods(self):
        """CT-05: LayerPipeline must have all required protocol methods."""
        required_methods = [
            'classify_layer',
            'get_orientation',
            'calculate_complexity',
            'analyze_layer',
            'analyze_layer_hierarchy',
            '_calculate_max_depth',
            'calculate_duration',
        ]
        for method_name in required_methods:
            self.assertTrue(
                hasattr(LayerPipeline, method_name),
                f"LayerPipeline missing method: {method_name}"
            )

    def test_ct06_timeline_pipeline_has_required_methods(self):
        """CT-06: TimelinePipeline must have all required protocol methods."""
        required_methods = [
            'build',
            'create_timeline',
            'plan_timeline',
            'plan_smart_timeline',
            'build_sequence_plan',
            'plan_smooth_camera_move',
            'calculate_viewport_bounds',
            'resolve_frame_rate',
            'resolve_preset',
            'calculate_to_seconds',
            'calculate_to_frames',
        ]
        for method_name in required_methods:
            self.assertTrue(
                hasattr(TimelinePipeline, method_name),
                f"TimelinePipeline missing method: {method_name}"
            )

    def test_ct07_scripting_validation_has_required_methods(self):
        """CT-07: ScriptingValidation must have all required protocol methods."""
        required_methods = [
            'validate_psd_layers',
            'resolve_compliance_level',
            'validate_psd_integrity',
            'verify_plan_integrity',
            'validate_module',
        ]
        for method_name in required_methods:
            self.assertTrue(
                hasattr(ScriptingValidation, method_name),
                f"ScriptingValidation missing method: {method_name}"
            )

    def test_ct08_scripting_agent_has_required_methods(self):
        """CT-08: ScriptingAgent must have all required aggregate methods."""
        required_methods = [
            'parse_psd',
            'classify_layers',
            'plan_narrative',
            'generate_timeline',
            'generate_manifest',
            'validate_psd',
            'wire',
        ]
        for method_name in required_methods:
            self.assertTrue(
                hasattr(ScriptingAgent, method_name),
                f"ScriptingAgent missing method: {method_name}"
            )


if __name__ == "__main__":
    unittest.main()
