"""
Module: validate_module.py

Tujuan:
    Module state → Module validation report untuk Animator capability.

Masalah:
    Animator sub-module (_06_services) perlu validasi independen untuk pre-flight checks.

Solusi:
    Validasi bahwa animator module memiliki semua exports yang diperlukan
    dan mematuhi konvensi manifest.
"""

from __future__ import annotations

import importlib
from typing import Any

from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
)
from src.core._01_taxonomy._01_value_objects._09_animation.animator_constants import (
    ANIMATOR_MODULE_NAME,
)

# Required exports dari animator capability
ANIMATOR_REQUIRED_EXPORT = "AnimatorAgent"


def _check_export_importable() -> tuple[str, str]:
    """Check if AnimatorAgent is importable using dynamic discovery.

    Returns:
        Tuple of (check_name, status).
    """
    try:
        module_path = "src.core._02_capabilities._02_animator.animator_agent"
        module = importlib.import_module(module_path)

        agent = getattr(module, ANIMATOR_REQUIRED_EXPORT, None)

        if agent and callable(agent):
            return (ANIMATOR_REQUIRED_EXPORT, STATUS_OK)
        return (ANIMATOR_REQUIRED_EXPORT, STATUS_ERROR)
    except (ImportError, ModuleNotFoundError):
        return (ANIMATOR_REQUIRED_EXPORT, STATUS_MISSING)


def _check_manifest_compliance() -> tuple[str, str]:
    """Check if animator __init__.py has Manifest section using dynamic discovery.

    Returns:
        Tuple of (check_name, status).
    """
    try:
        module_path = "src.core._02_capabilities._02_animator"
        target_module = importlib.import_module(module_path)

        docstring = target_module.__doc__ or ""
        if "Manifest:" in docstring:
            return ("manifest_compliance", STATUS_OK)
        return ("manifest_compliance", STATUS_MISSING)
    except (ImportError, ModuleNotFoundError):
        return ("manifest_compliance", STATUS_ERROR)


def _check_protocol_integrity() -> tuple[str, str]:
    """Check that animator protocol is properly defined.

    Returns:
        Tuple of (check_name, status).
    """
    try:
        module_path = "src.core._02_capabilities._02_animator.animator_protocol"
        module = importlib.import_module(module_path)

        protocol = getattr(module, "AnimatorProtocol", None)
        if protocol is not None:
            return ("animator_protocol", STATUS_OK)
        return ("animator_protocol", STATUS_MISSING)
    except (ImportError, ModuleNotFoundError):
        return ("animator_protocol", STATUS_ERROR)


def validate_module() -> ModuleValidationReport:
    """Validate the animator module.

    Performs the following checks:
    1. Verifies AnimatorAgent is importable
    2. Verifies __init__.py has Manifest section
    3. Verifies AnimatorProtocol is defined

    Returns:
        ModuleValidationReport with validation results.
    """
    errors: list[str] = []
    checks: dict[str, str] = {}

    # Check 1: Export importability
    export_name, export_status = _check_export_importable()
    checks[export_name] = export_status
    if export_status != STATUS_OK:
        errors.append(
            f"Cannot import '{ANIMATOR_REQUIRED_EXPORT}' from animator capability"
        )

    # Check 2: Manifest compliance
    manifest_name, manifest_status = _check_manifest_compliance()
    checks[manifest_name] = manifest_status
    if manifest_status != STATUS_OK:
        errors.append("animator capability missing 'Manifest:' section in __init__.py")

    # Check 3: Protocol integrity
    protocol_name, protocol_status = _check_protocol_integrity()
    checks[protocol_name] = protocol_status
    if protocol_status != STATUS_OK:
        errors.append("animator protocol (AnimatorProtocol) not found")

    # Build report
    if errors:
        return ModuleValidationReport.failed(
            module_name=ANIMATOR_MODULE_NAME,
            errors=errors,
            checks=checks,
        )

    return ModuleValidationReport.passed(
        module_name=ANIMATOR_MODULE_NAME,
        checks=checks,
    )
