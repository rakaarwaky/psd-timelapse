from __future__ import annotations

import importlib
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
MODULE_ROOTS = (
    REPOSITORY_ROOT / "modules" / "shared" / "src" / "compositor",
    REPOSITORY_ROOT / "modules" / "compositor" / "src",
)


def _module_name(path: Path) -> str:
    """Convert a repository Python path to its importable module name."""
    return ".".join(path.relative_to(REPOSITORY_ROOT).with_suffix("").parts)


def test_every_compositor_module_imports_without_runtime_errors() -> None:
    """Import every Compositor module through the same repository package root."""
    sys.path.insert(0, str(REPOSITORY_ROOT))
    try:
        module_paths = sorted(
            path
            for module_root in MODULE_ROOTS
            for path in module_root.rglob("*.py")
            if path.name != "__init__.py"
        )
        assert module_paths
        for path in module_paths:
            importlib.import_module(_module_name(path))
    finally:
        sys.path.remove(str(REPOSITORY_ROOT))
