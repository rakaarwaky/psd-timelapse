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


def _check_validate_inputs_importable() -> tuple[str, str]:
    """Check that validate_inputs function is importable.

    Returns:
        Tuple of (check_name, status).
    """
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        STATUS_ERROR,
        STATUS_OK,
    )

    try:
        # Dynamic import to test importability - noqa needed
        from src.core._02_capabilities._05_system._03_factories.validate_inputs import (
            validate_layers,  # noqa: PLC0415
        )

        # Verify it's callable
        if callable(validate_layers):
            return ("validate_inputs", STATUS_OK)
        return ("validate_inputs", STATUS_ERROR)
    except ImportError:
        return ("validate_inputs", STATUS_ERROR)


def _check_manifest_compliance() -> tuple[str, str]:
    """Check that the module's __init__.py has Manifest section.

    Returns:
        Tuple of (check_name, status).
    """
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        MANIFEST_HEADER,
        STATUS_ERROR,
        STATUS_OK,
    )

    try:
        # Dynamic import to check parent module docstring - noqa needed
        from .. import __doc__ as module_docstring  # noqa: PLC0415

        if module_docstring and MANIFEST_HEADER in module_docstring:
            return ("manifest_compliance", STATUS_OK)
        return ("manifest_compliance", STATUS_ERROR)
    except (ImportError, AttributeError):
        return ("manifest_compliance", STATUS_ERROR)


def validate_module() -> "ModuleValidationReport":
    """Validate the script_director module.

    Performs module-level validation:
    - Checks that validate_inputs is importable
    - Checks that module docstring contains Manifest section

    Returns:
        ModuleValidationReport with validation results.
    """
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        SCRIPTING_MODULE_NAME,
        STATUS_ERROR,
        ModuleValidationReport,
    )

    errors: list[str] = []
    checks: dict[str, str] = {}

    # Check 1: validate_inputs is importable
    check_name, status = _check_validate_inputs_importable()
    checks[check_name] = status
    if status == STATUS_ERROR:
        errors.append(f"{SCRIPTING_MODULE_NAME}: validate_inputs not importable")

    # Check 2: manifest compliance
    check_name, status = _check_manifest_compliance()
    checks[check_name] = status
    if status == STATUS_ERROR:
        errors.append(f"{SCRIPTING_MODULE_NAME}: missing Manifest section in docstring")

    # Build report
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
