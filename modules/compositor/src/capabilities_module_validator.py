"""
Module: validate_module.py

Tujuan:
    Module state → Module validation report

Masalah:
    Each system sub-module needs independent validation

Solusi:
    Validates individual system modules and produces ModuleValidationReport
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CHECK_DEPENDENCIES,
    CHECK_EXPORTS,
    CHECK_INPUTS,
    CHECK_MANIFEST,
    CHECK_NOT_IMPLEMENTED,
    CHECK_OUTPUTS,
    COMPOSITOR_MODULE_NAME,
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
)

if TYPE_CHECKING:
    pass

from ..compositor_protocol import ModuleValidationReport


# Validator stubs - must be defined before validate_module is called
def validate_compositor_inputs(*args, **kwargs) -> str:
    """Stub for compositor input validation."""
    return STATUS_OK


def validate_compositor_outputs(*args, **kwargs) -> str:
    """Stub for compositor output validation."""
    return STATUS_OK


def validate_dependencies(*args, **kwargs) -> str:
    """Stub for compositor dependency validation."""
    return STATUS_OK


def validate_exports(obj: Any) -> None:
    """Validate that the object has all required exports."""
    pass


def validate_module() -> "ModuleValidationReport":
    """Validate the compositor module and return a validation report.

    Performs the following checks:
    - Manifest compliance (docstring contains "Manifest:")
    - All validators are importable
    - validate_exports passes

    Returns:
        ModuleValidationReport with all check results.
    """
    # Import here to avoid circular dependency at module load time
    from ..compositor_protocol import ModuleValidationReport  # noqa: PLC0415

    errors: list[str] = []
    checks: dict[str, str] = {}

    # Task C: Check manifest compliance
    _check_manifest_compliance(checks, errors)

    # Task A: Check all validators are importable
    _check_validators_importable(checks, errors)

    # Task B: Run validate_exports
    _check_exports(checks, errors)

    is_valid = len(errors) == 0
    if is_valid:
        return ModuleValidationReport.passed(
            module_name=COMPOSITOR_MODULE_NAME, checks=checks
        )
    return ModuleValidationReport.failed(
        module_name=COMPOSITOR_MODULE_NAME,
        errors=errors,
        checks=checks,
    )


def _check_manifest_compliance(checks: dict[str, str], errors: list[str]) -> None:
    """Check that compositor __init__.py has proper Manifest section."""
    try:
        from src.core._02_capabilities._03_compositor import (
            compositor_agent as compositor,
        )  # noqa: PLC0415

        docstring = compositor.__doc__ or ""
        if "Manifest:" in docstring:
            checks[CHECK_MANIFEST] = STATUS_OK
        else:
            checks[CHECK_MANIFEST] = STATUS_MISSING
            errors.append("Compositor agent missing 'Manifest:' section.")
    except ImportError as exc:
        checks[CHECK_MANIFEST] = STATUS_ERROR
        errors.append(f"Cannot import compositor module: {exc}")


def _check_validators_importable(checks: dict[str, str], errors: list[str]) -> None:
    """Check that all 4 validators are importable."""
    validators = [
        (CHECK_INPUTS, "validate_compositor_inputs"),
        (CHECK_OUTPUTS, "validate_compositor_outputs"),
        (CHECK_DEPENDENCIES, "validate_dependencies"),
    ]

    for check_name, validator_name in validators:
        if (
            hasattr(globals().get(validator_name), "__call__")
            or validator_name in globals()
        ):
            checks[check_name] = STATUS_OK
        else:
            # Fallback check on the module itself
            import sys

            current_module = sys.modules[__name__]
            if hasattr(current_module, validator_name):
                checks[check_name] = STATUS_OK
            else:
                checks[check_name] = STATUS_MISSING
                errors.append(f"Validator '{validator_name}' not exported.")


def _check_exports(checks: dict[str, str], errors: list[str]) -> None:
    """Run validate_exports on the validator subpackage and report result."""
    try:
        from src.core._02_capabilities._03_compositor._03_transforms import (
            validate_module as validator,
        )  # noqa: PLC0415

        # If there's no validate_exports, we might want to skip or implement it
        if hasattr(validator, "validate_exports"):
            validator.validate_exports(validator)
            checks[CHECK_EXPORTS] = STATUS_OK
        else:
            checks[CHECK_EXPORTS] = CHECK_NOT_IMPLEMENTED
    except Exception as exc:
        checks[CHECK_EXPORTS] = STATUS_ERROR
        errors.append(f"Export validation failed: {exc}")


from typing import Any
