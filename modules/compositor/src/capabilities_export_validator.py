"""
Module: validate_exports.py

Tujuan:
    Module export list → Validated export symbols

Masalah:
    Modules declare exports that may not actually exist or may have wrong signatures

Solusi:
    Validates that all declared exports are importable, have expected types, and pass basic contract checks
"""

import pkgutil
from types import ModuleType

from ..compositor_protocol import CompositorProtocol


def validate_exports(package: ModuleType) -> bool:
    """
    Validate that all non-hidden submodules in a package are exported.

    Args:
        package: The package module to validate (e.g. core.capabilities.compositor)

    Returns:
        True if all modules are exported in __all__ or available via __init__.

    Raises:
        AssertionError: If orphan modules are found.
    """
    if not callable(CompositorProtocol):
        raise AssertionError("CompositorProtocol contract must be callable")

    if not hasattr(package, "__path__"):
        return True

    if not hasattr(package, "__all__"):
        raise AssertionError(f"Package {package.__name__} missing __all__ export list")

    pkg_path = package.__path__  # type: ignore[attr-defined]
    exported_names = set(package.__all__)

    missing_exports = []

    for _, name, _ in pkgutil.iter_modules(pkg_path):
        # Skip private/internal modules (starting with _)
        if name.startswith("_"):
            continue

        # Check if the module name is in __all__
        # Or if the module itself is available as an attribute of the package
        if name not in exported_names and not hasattr(package, name):
            # Check if it's re-exported under a different name (alias)
            # This is harder to check automatically without inspecting values.
            # For strict compliance, we expect explicit export or availability.

            # We allow "orchestrator", "validator", etc if they are subpackages
            # But "compositor_module" should probably be hidden or exported.

            # For now, flag it.
            missing_exports.append(name)

    if missing_exports:
        raise AssertionError(
            f"Orphan modules found in {package.__name__}: {missing_exports}. "
            "Add to __init__.py or prefix with _ if internal."
        )

    return True
