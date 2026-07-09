"""
Validation Module

Responsibilities:
- PSD compliance level resolution
- PSD integrity validation
- Plan/renderable integrity verification
- Module-level validation checks
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    SCRIPTING_MODULE_NAME,
)
from modules.shared.src.scripting.contract_scripting_protocol import (
    STATUS_ERROR,
    STATUS_OK,
    ModuleValidationReport,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    PsdValidationResult,
    ResultBox,
    Ok,
    Err,
    SpecPsdIntegrity,
    SpecRenderable,
    ValidationRule,
    ValidationRuleValue,
    AssetType,
)


def resolve_compliance_level(raw: str) -> "PsdComplianceLevel":
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return PsdComplianceLevel(normalized.lower())
    except ValueError:
        try:
            return PsdComplianceLevel[normalized]
        except KeyError:
            return next(iter(PsdComplianceLevel))


def has_critical_issues(result: "PsdValidationResult") -> bool:
    if not hasattr(result, "issues"):
        return False
    return any(
        getattr(issue, "severity", "").lower() == "critical" for issue in result.issues
    )


def count_issues(result: "PsdValidationResult") -> int:
    if not hasattr(result, "issues"):
        return 0
    return len(result.issues)


def validate_psd_integrity(
    constraints: "PsdIntegrityConstraints", spec: "SpecPsdIntegrity"
) -> "PsdValidationResult":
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


def verify_plan_integrity(
    rules: List["ValidationRuleValue"], plan_spec: "SpecRenderable"
) -> "ResultBox":
    for rule in rules:
        if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
            return ResultBox(Err(f"Validation rule failed: {rule.name}"))

    return ResultBox(Ok("Integrity verified"))


def _check_validate_inputs_importable() -> Tuple[str, str]:
    try:
        from modules.scripting.src.capabilities_layer_pipeline import (
            validate_psd_layers,
        )

        if callable(validate_psd_layers):
            return ("validate_inputs", STATUS_OK)
    except ImportError:
        pass

    return ("validate_inputs", STATUS_ERROR)


def _check_manifest_compliance() -> Tuple[str, str]:
    try:
        from modules.scripting.src import __doc__ as module_docstring

        if module_docstring and "Manifest" in (module_docstring or ""):
            return ("manifest_compliance", STATUS_OK)
    except (ImportError, AttributeError):
        pass

    return ("manifest_compliance", STATUS_ERROR)


def validate_module() -> "ModuleValidationReport":
    errors: List[str] = []
    checks: Dict[str, str] = {}

    check_name, status = _check_validate_inputs_importable()
    checks[check_name] = status
    if status == STATUS_ERROR:
        errors.append(f"{SCRIPTING_MODULE_NAME}: validate_inputs not importable")

    check_name, status = _check_manifest_compliance()
    checks[check_name] = status
    if status == STATUS_ERROR:
        errors.append(f"{SCRIPTING_MODULE_NAME}: missing Manifest section in docstring")

    if errors:
        return ModuleValidationReport.failed(
            module_name=SCRIPTING_MODULE_NAME,
            errors=errors,
            checks=checks,
        )

    return ModuleValidationReport.passed(
        module_name=SCRIPTING_MODULE_NAME,
        checks=checks,
    )
