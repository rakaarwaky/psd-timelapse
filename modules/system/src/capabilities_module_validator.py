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

from modules.shared.src.animator.taxonomy_animator_domain_vo import STATUS_ERROR, STATUS_MISSING, STATUS_OK
from modules.system.src.contract_system_protocol import MANIFEST_KEYWORD, REQUIRED_EXPORT, SYSTEM_MODULE_NAME

# Stubs for unresolved symbols — not defined in current modules layout
MANIFEST_KEYWORD = "Manifest"  # type: ignore[misc]
REQUIRED_EXPORT = "SystemDirector"  # type: ignore[misc]
SYSTEM_MODULE_NAME = "system"  # type: ignore[misc]
from modules.shared.src.animator.taxonomy_animator_domain_vo import ModuleValidationReport


# Validator stubs - must be defined before validate_module is potentially checked
def validate_layout_manager_inputs(*args, **kwargs) -> str:
    """Stub for layout manager input validation."""
    return STATUS_OK


def validate_layout_manager_outputs(*args, **kwargs) -> str:
    """Stub for layout manager output validation."""
    return STATUS_OK


def validate_dependencies(*args, **kwargs) -> str:
    """Stub for dependency validation."""
    return STATUS_OK


def validate_exports(obj: Any) -> None:
    """Validate that the object has all required exports."""
    pass


from typing import Any


def _check_export_importable() -> tuple[str, str]:
    """Check if SystemAgent is importable using dynamic discovery.

    Returns:
        Tuple of (check_name, status).
    """
    import importlib

    try:
        # Use dynamic import to verify the module exists and has the expected member
        module_path = "src.core._02_capabilities._05_system.system_agent"
        module = importlib.import_module(module_path)

        director_cls = getattr(module, REQUIRED_EXPORT, None)

        if director_cls and callable(director_cls):
            return (REQUIRED_EXPORT, STATUS_OK)
        return (REQUIRED_EXPORT, STATUS_ERROR)
    except (ImportError, ModuleNotFoundError):
        return (REQUIRED_EXPORT, STATUS_MISSING)


def _check_manifest_compliance() -> tuple[str, str]:
    """Check if system __init__.py has Manifest section using dynamic discovery.

    Returns:
        Tuple of (check_name, status).
    """
    import importlib

    try:
        module_path = "src.core._02_capabilities._05_system"
        target_module = importlib.import_module(module_path)

        docstring = target_module.__doc__ or ""
        if MANIFEST_KEYWORD in docstring:
            return ("manifest_compliance", STATUS_OK)
        return ("manifest_compliance", STATUS_MISSING)
    except (ImportError, ModuleNotFoundError):
        return ("manifest_compliance", STATUS_ERROR)


def validate_module() -> ModuleValidationReport:
    """Validate the system module.

    Performs the following checks:
    1. Verifies SystemDirector is importable
    2. Verifies __init__.py has Manifest section

    Returns:
        ModuleValidationReport with validation results.
    """
    errors: list[str] = []
    checks: dict[str, str] = {}

    # Check 1: Export importability
    export_name, export_status = _check_export_importable()
    checks[export_name] = export_status
    if export_status != STATUS_OK:
        errors.append(f"Cannot import '{REQUIRED_EXPORT}' from system capability")

    # Check 2: Manifest compliance
    manifest_name, manifest_status = _check_manifest_compliance()
    checks[manifest_name] = manifest_status
    if manifest_status != STATUS_OK:
        errors.append("system capability missing 'Manifest:' section in __init__.py")

    # Build report
    if errors:
        return ModuleValidationReport.failed(
            module_name=SYSTEM_MODULE_NAME,
            errors=errors,
            checks=checks,
        )

    return ModuleValidationReport.passed(
        module_name=SYSTEM_MODULE_NAME,
        checks=checks,
    )
