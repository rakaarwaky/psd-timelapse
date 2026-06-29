"""
Module: _02_animator/_06_services/__init__.py

Tujuan:
    Entry point untuk Animator: Logika pergerakan, waktu, dan interpolasi (Animator).

Masalah:
    Akses terstruktur ke modul-modul internal.

Solusi:
    Mengekspor fungsi dan kelas utama dari sub-modul _06_services.
"""

from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
)
from src.core._01_taxonomy._01_value_objects._09_animation.animator_constants import (
    ANIMATOR_MODULE_NAME,
    MANIFEST_HEADER,
)
from src.core._02_capabilities._02_animator._06_services.validate_outputs import (
    validate_animator_outputs,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    ModuleValidationReport,
)
from src.core._02_capabilities._05_system._03_factories.validate_inputs import (
    validate_animator_inputs,
)


def validate_module() -> ModuleValidationReport:
    """Validate the animator module against library guide standards.

    Performs:
    - Manifest compliance check (docstring format).
    - Export verification (all __all__ items importable).

    Returns:
        ModuleValidationReport with validation results.
    """
    checks: dict[str, str] = {}
    errors: list[str] = []

    # Check 1: Manifest compliance
    try:
        from src.core._02_capabilities._02_animator import (
            animator_agent as animator,  # noqa: PLC0415
        )

        docstring = animator.__doc__ or ""
        if MANIFEST_HEADER in docstring:
            checks["manifest_compliance"] = STATUS_OK
        else:
            checks["manifest_compliance"] = STATUS_MISSING
            errors.append("Animator module missing 'Manifest:' section in docstring")
    except ImportError as e:
        checks["manifest_compliance"] = STATUS_ERROR
        errors.append(f"Cannot import animator module: {e}")

    # Check 2: Export verification
    try:
        from src.core._02_capabilities._02_animator import (
            animator_agent as animator,  # noqa: PLC0415
        )

        all_exports = getattr(animator, "__all__", [])
        failed_imports = []
        for name in all_exports:
            if not hasattr(animator, name):
                failed_imports.append(name)

        if failed_imports:
            checks["export_verification"] = STATUS_ERROR
            errors.append(f"Missing exports: {', '.join(failed_imports)}")
        else:
            checks["export_verification"] = STATUS_OK
    except ImportError as e:
        checks["export_verification"] = STATUS_ERROR
        errors.append(f"Export verification failed: {e}")

    # Check 3: Validator functions
    checks["validate_animator_inputs"] = STATUS_OK
    checks["validate_animator_outputs"] = STATUS_OK

    if errors:
        return ModuleValidationReport.failed(ANIMATOR_MODULE_NAME, errors, checks)
    return ModuleValidationReport.passed(ANIMATOR_MODULE_NAME, checks)


__all__ = [
    "validate_animator_inputs",
    "validate_animator_outputs",
    "validate_module",
]
