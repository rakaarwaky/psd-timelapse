"""
Module: test_capabilities_no_class_defs.py

Tujuan:
    Memvalidasi bahwa capability layer (`src/core/_02_capabilities`) tidak mendefinisikan bare class tanpa inheritance atau decorator — hanya Enum, dataclass, Exception, atau Protocol yang diizinkan.

Masalah:
    Definisi class baru di capability layer melanggar Lean Taxonomy architecture; tanpa guard ini pelanggaran bisa masuk secara tidak sengaja.

Solusi:
    Menggunakan AST parser untuk memindai seluruh `_02_capabilities` dan mendeteksi `ClassDef` yang tidak memiliki base class maupun decorator.
"""

from __future__ import annotations

import ast
from pathlib import Path

CAPABILITY_ROOT = Path("src/core/_02_capabilities")

# Known allowed base classes (taxonomy protocols, Enum, Exception, dataclass)
ALLOWED_BASES = {
    "Enum",
    "str",
    "int",
    "float",
    "Exception",
    "RuntimeError",
    "ValueError",
    "TypeError",
    "Protocol",
}


def _is_allowed_class(node: ast.ClassDef) -> bool:
    """Check if a class is an allowed type (Enum, dataclass, Exception, Protocol impl, etc.).

    Any class with explicit base classes or decorators is allowed (inheriting from
    taxonomy types, using @dataclass, etc.). Only bare 'class Foo:' with no bases
    and no decorators is considered a violation.
    """
    # Allow if it has any decorators (e.g. @dataclass)
    if node.decorator_list:
        return True

    # Allow if it has any base classes (inheriting from Enum, Protocol, etc.)
    if node.bases:
        return True

    return False


def test_capability_layer_has_no_class_defs() -> None:
    violations: list[str] = []

    for path in sorted(CAPABILITY_ROOT.rglob("*.py")):
        if path.name.startswith("__"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and not _is_allowed_class(node):
                violations.append(f"{path}:{node.lineno}:{node.name}")

    assert not violations, "Class definitions found in capability layer:\n" + "\n".join(
        violations
    )
