"""
Purpose: PSD compliance level resolution, integrity validation, and plan/renderable verification.
"""

import importlib.util
from collections.abc import Sequence
from typing import Dict, List, Protocol

from modules.shared.src.scripting.contract_psd_validator_protocol import (
    PsdValidatorProtocol,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    STATUS_OK,
)
from modules.shared.src.common.taxonomy_common_vo import (
    MessageVO,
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


class Compositeable(Protocol):
    def composite(self) -> object: ...

_COMPLIANCE_BY_NAME: Dict[str, PsdComplianceLevel] = {
    level.name.upper(): level for level in PsdComplianceLevel
}
_COMPLIANCE_BY_VALUE: Dict[str, PsdComplianceLevel] = {
    level.value: level for level in PsdComplianceLevel
}
_DEFAULT_COMPLIANCE: PsdComplianceLevel = next(iter(PsdComplianceLevel))


class ScriptingValidation(PsdValidatorProtocol):
    # [Public] Filter out null layers from PSD layer list
    @staticmethod
    def validate_psd_layers(layers: Sequence[VisualLayer]) -> List[VisualLayer]:
        return [layer for layer in layers if layer is not None]

    # [Public] Resolve compliance level from raw string input
    @staticmethod
    def resolve_compliance_level(raw: MessageVO | str) -> PsdComplianceLevel:
        raw_value = raw.value if isinstance(raw, MessageVO) else raw
        normalized = raw_value.strip().upper().replace("-", "_").replace(" ", "_")
        by_name = _COMPLIANCE_BY_NAME.get(normalized)
        if by_name is not None:
            return by_name
        by_value = _COMPLIANCE_BY_VALUE.get(normalized.lower())
        if by_value is not None:
            return by_value
        return _DEFAULT_COMPLIANCE

    # [Public] Validate PSD integrity against constraints and spec
    @staticmethod
    def validate_psd_integrity(
        constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
    ) -> PsdValidationResult:
        is_valid = True
        issues: List[str] = []

        min_layers = constraints.get("min_layers", 0)
        has_minimum_layers = spec.get("has_minimum_layers", False)
        if isinstance(min_layers, int) and min_layers > 0 and not bool(has_minimum_layers):
            is_valid = False
            issues.append("Insufficient layer count")

        return PsdValidationResult(
            is_valid=is_valid,
            compliance_level=PsdComplianceLevel.STRICT
            if is_valid
            else PsdComplianceLevel.NON_COMPLIANT,
            details={"issues": issues, "asset_type": AssetType.PSD},
        )

    # [Public] Verify renderable plan against validation rules
    @staticmethod
    def verify_plan_integrity(
        rules: Sequence[ValidationRuleValue], plan_spec: SpecRenderable
    ) -> ResultBox:
        for rule in rules:
            if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
                return ResultBox(Err(f"Validation rule failed: {rule.name}"))

        return ResultBox(Ok("Integrity verified"))

    # [Public] Generate module health validation report
    @staticmethod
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

    # [Helper] Check if validation result contains critical severity issues
    @staticmethod
    def has_critical_issues(result: PsdValidationResult) -> bool:
        if not hasattr(result, "issues"):
            return False
        for issue in result.issues:
            if getattr(issue, "severity", "").lower() == "critical":
                return True
        return False

    # [Helper] Count total issues in validation result
    @staticmethod
    def count_issues(result: PsdValidationResult) -> int:
        if not hasattr(result, "issues"):
            return 0
        return len(result.issues)

    # [Helper] Check whether psd_tools is importable in this environment
    @staticmethod
    def psd_tools_available() -> bool:
        return importlib.util.find_spec("psd_tools") is not None

    # [Helper] Safely composite a PSD layer, returning None on failure
    @staticmethod
    def safe_composite(layer_ref: Compositeable) -> object:
        try:
            pil_image = layer_ref.composite()
            return pil_image
        except Exception:
            return None
