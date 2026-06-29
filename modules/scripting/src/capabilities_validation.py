"""
Validation Module

Combines: psd_compliance_checker, integrity_checker, module_validator

Responsibilities:
- PSD compliance level resolution and issue counting
- PSD integrity validation against constraints
- Module-level validation checks
"""

from __future__ import annotations

from ..scripting_protocol import (
    AssetType,
    Err,
    Ok,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    PsdValidationResult,
    ResultBox,
    SpecPsdIntegrity,
    SpecRenderable,
    ValidationRule,
    ValidationRuleValue,
)


# --- PSD Compliance Checker ---


def resolve_compliance_level(raw: str) -> PsdComplianceLevel:
    """Normalize string to PsdComplianceLevel enum. Fallback to first member."""
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return PsdComplianceLevel(normalized.lower())
    except ValueError:
        try:
            return PsdComplianceLevel[normalized]
        except KeyError:
            return next(iter(PsdComplianceLevel))


def has_critical_issues(result: PsdValidationResult) -> bool:
    """Check if validation result contains critical issues."""
    if not hasattr(result, "issues"):
        return False
    return any(
        getattr(issue, "severity", "").lower() == "critical" for issue in result.issues
    )


def count_issues(result: PsdValidationResult) -> int:
    """Count total validation issues."""
    if not hasattr(result, "issues"):
        return 0
    return len(result.issues)


# --- Integrity Checker ---


def validate_psd_integrity(
    constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
) -> PsdValidationResult:
    """Validate a PSD file against specific integrity constraints and standards."""
    is_valid = True
    issues = []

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
    rules: list[ValidationRuleValue], plan_spec: SpecRenderable
) -> ResultBox:
    """Verify that an animation plan meets all renderable requirements."""
    for rule in rules:
        if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
            return ResultBox(Err(f"Validation rule failed: {rule.name}"))

    return ResultBox(Ok("Integrity verified"))


# --- Module Validator ---


def _check_validate_inputs_importable() -> tuple[str, str]:
    """Check that validate_inputs function is importable."""
    from ..scripting_protocol import (
        STATUS_ERROR,
        STATUS_OK,
    )

    try:
        from src.core._02_capabilities._05_system._03_factories.validate_inputs import (
            validate_layers,
        )

        if callable(validate_layers):
            return ("validate_inputs", STATUS_OK)
        return ("validate_inputs", STATUS_ERROR)
    except ImportError:
        return ("validate_inputs", STATUS_ERROR)


def _check_manifest_compliance() -> tuple[str, str]:
    """Check that the module's __init__.py has Manifest section."""
    from ..scripting_protocol import (
        MANIFEST_HEADER,
        STATUS_ERROR,
        STATUS_OK,
    )

    try:
        from .. import __doc__ as module_docstring

        if module_docstring and MANIFEST_HEADER in module_docstring:
            return ("manifest_compliance", STATUS_OK)
        return ("manifest_compliance", STATUS_ERROR)
    except (ImportError, AttributeError):
        return ("manifest_compliance", STATUS_ERROR)


def validate_module():
    """Validate the script_director module."""
    from ..scripting_protocol import (
        SCRIPTING_MODULE_NAME,
        STATUS_ERROR,
        ModuleValidationReport,
    )

    errors: list[str] = []
    checks: dict[str, str] = {}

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
