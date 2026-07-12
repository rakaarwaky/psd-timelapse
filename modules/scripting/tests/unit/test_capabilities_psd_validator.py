"""Unit tests for ScriptingValidation capability.

Test IDs: UT-VD-01 to UT-VD-07 from FRD §10.3.4.
"""

import unittest
from modules.scripting.src.capabilities_psd_validator import ScriptingValidation
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    PsdComplianceLevel,
    ValidationRule,
    RuleIdVO,
    ConditionVO,
    ErrorMessageVO,
    SeverityVO,
)
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer


def _make_visual_layer(layer_id: str = "l1") -> VisualLayer:
    return VisualLayer(
        layer_id=LayerId(layer_id),
        name=LayerName(value=f"Layer {layer_id}"),
        z_layer=ZLayer.MIDDLE,
        bounds=Bounds(x=0, y=0, width=100, height=100),
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode="normal",
        content_type=ContentType.CONTENT,
    )


class TestComplianceLevelResolution(unittest.TestCase):
    """UT-VD-01 to UT-VD-03: Compliance level resolution."""

    def test_ut_vd_01_strict(self):
        """UT-VD-01: 'strict' → STRICT compliance."""
        result = ScriptingValidation.resolve_compliance_level("strict")
        self.assertEqual(result, PsdComplianceLevel.STRICT)

    def test_ut_vd_01_strict_uppercase(self):
        """UT-VD-01: 'STRICT' → STRICT compliance."""
        result = ScriptingValidation.resolve_compliance_level("STRICT")
        self.assertEqual(result, PsdComplianceLevel.STRICT)

    def test_ut_vd_02_invalid_falls_back(self):
        """UT-VD-02: Invalid input → first enumerated level (STRICT)."""
        result = ScriptingValidation.resolve_compliance_level("invalid")
        self.assertEqual(result, PsdComplianceLevel.STRICT)

    def test_ut_vd_02_unknown_string(self):
        """UT-VD-02: 'unknown' → fallback."""
        result = ScriptingValidation.resolve_compliance_level("unknown")
        self.assertIsInstance(result, PsdComplianceLevel)

    def test_ut_vd_03_non_compliant(self):
        """UT-VD-03: 'non_compliant' → NON_COMPLIANT."""
        result = ScriptingValidation.resolve_compliance_level("non_compliant")
        self.assertEqual(result, PsdComplianceLevel.NON_COMPLIANT)

    def test_ut_vd_03_non_compliant_with_hyphen(self):
        """UT-VD-03: 'non-compliant' → NON_COMPLIANT."""
        result = ScriptingValidation.resolve_compliance_level("non-compliant")
        self.assertEqual(result, PsdComplianceLevel.NON_COMPLIANT)

    def test_resolve_compliance_with_spaces(self):
        """Compliance with spaces normalized."""
        result = ScriptingValidation.resolve_compliance_level("  strict  ")
        self.assertEqual(result, PsdComplianceLevel.STRICT)


class TestPSDIntegrityValidation(unittest.TestCase):
    """UT-VD-04 to UT-VD-05: PSD integrity validation."""

    def test_ut_vd_04_valid_constraints(self):
        """UT-VD-04: Valid constraints → valid result."""
        constraints = {"min_layers": 1}
        spec = {"has_minimum_layers": True, "layer_count": 5}
        result = ScriptingValidation.validate_psd_integrity(constraints, spec)
        self.assertTrue(result.is_valid)

    def test_ut_vd_05_insufficient_layers(self):
        """UT-VD-05: Fewer layers than minimum → invalid."""
        constraints = {"min_layers": 10}
        spec = {"has_minimum_layers": False, "layer_count": 3}
        result = ScriptingValidation.validate_psd_integrity(constraints, spec)
        self.assertFalse(result.is_valid)

    def test_ut_vd_04_zero_min_layers(self):
        """UT-VD-04: min_layers=0 → always valid."""
        constraints = {"min_layers": 0}
        spec = {"has_minimum_layers": False, "layer_count": 0}
        result = ScriptingValidation.validate_psd_integrity(constraints, spec)
        self.assertTrue(result.is_valid)

    def test_ut_vd_05_valid_with_many_layers(self):
        """UT-VD-05: Many layers > min → valid."""
        constraints = {"min_layers": 5}
        spec = {"has_minimum_layers": True, "layer_count": 20}
        result = ScriptingValidation.validate_psd_integrity(constraints, spec)
        self.assertTrue(result.is_valid)


class TestPlanIntegrityVerification(unittest.TestCase):
    """UT-VD-06 to UT-VD-07: Plan integrity verification."""

    def test_ut_vd_07_empty_rules(self):
        """UT-VD-07: No rules → success."""
        result = ScriptingValidation.verify_plan_integrity([], {})
        self.assertIsNotNone(result)


class TestPSDLayersValidation(unittest.TestCase):
    """Additional: PSD layer filtering tests."""

    def test_validate_psd_layers_filters_none(self):
        layer1 = _make_visual_layer("l1")
        layer2 = _make_visual_layer("l2")
        result = ScriptingValidation.validate_psd_layers([layer1, None, layer2, None])
        self.assertEqual(len(result), 2)

    def test_validate_psd_layers_empty(self):
        result = ScriptingValidation.validate_psd_layers([])
        self.assertEqual(len(result), 0)

    def test_validate_psd_layers_all_valid(self):
        layers = [_make_visual_layer(f"l{i}") for i in range(5)]
        result = ScriptingValidation.validate_psd_layers(layers)
        self.assertEqual(len(result), 5)


if __name__ == "__main__":
    unittest.main()
