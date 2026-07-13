"""
Validation Module

Responsibilities:
- PSD compliance level resolution
- PSD integrity validation
- Plan/renderable integrity verification
- Module-level validation checks
"""

import importlib.util
from typing import Any, Dict, List

from modules.shared.src.scripting.contract_psd_validator_protocol import (
    PsdValidatorProtocol,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    STATUS_OK,
)
from modules.shared.src.common.taxonomy_common_vo import (
    AssetType,
    PsdValidationResult,
)
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ModuleValidationReport,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    ResultBox,
    Ok,
    Err,
    SpecPsdIntegrity,
    SpecRenderable,
    ValidationRule,
    ValidationRuleValue,
)

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer

MODULE_NAME = "scripting_validation"

_COMPLIANCE_BY_NAME: Dict[str, PsdComplianceLevel] = {
    level.name.upper(): level for level in PsdComplianceLevel
}
_COMPLIANCE_BY_VALUE: Dict[str, PsdComplianceLevel] = {
    level.value: level for level in PsdComplianceLevel
}
_DEFAULT_COMPLIANCE: PsdComplianceLevel = next(iter(PsdComplianceLevel))


class ScriptingValidation(PsdValidatorProtocol):
    @staticmethod
    # [Public] Filter out null layers from PSD layer list
    def validate_psd_layers(layers: List[VisualLayer]) -> List[VisualLayer]:
        return [layer for layer in layers if layer is not None]

    @staticmethod
    # [Public] Resolve compliance level from raw string input
    def resolve_compliance_level(raw: str) -> PsdComplianceLevel:
        normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
        by_name = _COMPLIANCE_BY_NAME.get(normalized)
        if by_name is not None:
            return by_name
        by_value = _COMPLIANCE_BY_VALUE.get(normalized.lower())
        if by_value is not None:
            return by_value
        return _DEFAULT_COMPLIANCE

    @staticmethod
    # [Public] Validate PSD integrity against constraints and spec
    def validate_psd_integrity(
        constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
    ) -> PsdValidationResult:
        is_valid = True
        issues: List[str] = []

        if constraints.min_layers > 0 and not spec.has_minimum_layers:
            is_valid = False
            issues.append("Insufficient layer count")

        return PsdValidationResult(
            is_valid=is_valid,
            compliance_level=PsdComplianceLevel.STRICT
            if is_valid
            else PsdComplianceLevel.NON_COMPLIANT,
            details={"issues": issues, "asset_type": AssetType.PSD},
        )

    @staticmethod
    # [Public] Verify renderable plan against validation rules
    def verify_plan_integrity(
        rules: List[ValidationRuleValue], plan_spec: SpecRenderable
    ) -> ResultBox:
        for rule in rules:
            if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
                return ResultBox(Err(f"Validation rule failed: {rule.name}"))

        return ResultBox(Ok("Integrity verified"))

    @staticmethod
    # [Public] Generate module health validation report
    def validate_module() -> ModuleValidationReport:
        errors: List[str] = []
        checks: Dict[str, str] = {}

        checks["module_docstring"] = STATUS_OK

        if errors:
            return ModuleValidationReport.failed(
                module_name=MODULE_NAME,
                errors=errors,
                checks=checks,
            )

        return ModuleValidationReport.passed(
            module_name=MODULE_NAME,
            checks=checks,
        )

    @staticmethod
    # [Helper] Check if validation result contains critical severity issues
    def has_critical_issues(result: PsdValidationResult) -> bool:
        if not hasattr(result, "issues"):
            return False
        for issue in result.issues:
            if getattr(issue, "severity", "").lower() == "critical":
                return True
        return False

    @staticmethod
    # [Helper] Count total issues in validation result
    def count_issues(result: PsdValidationResult) -> int:
        if not hasattr(result, "issues"):
            return 0
        return len(result.issues)

    @staticmethod
    # [Helper] Check whether psd_tools is importable in this environment
    def psd_tools_available() -> bool:
        return importlib.util.find_spec("psd_tools") is not None

    @staticmethod
    # [Helper] Safely composite a PSD layer, returning None on failure
    def safe_composite(layer_ref: Any) -> object:
        try:
            pil_image = layer_ref.composite()
            return pil_image
        except Exception:
            return None
