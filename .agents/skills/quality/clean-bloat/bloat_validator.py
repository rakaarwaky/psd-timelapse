#!/usr/bin/env python3
"""
bloat_validator.py - Validation script for clean-bloat skill.

PURPOSE: Final verification after manual cleanup.
WHEN: Run AFTER the main workflow (ask "Why?" for each function, remove bloat).

USAGE:
    python .agents/skills/validation/clean-bloat/bloat_validator.py modules/animator/src/
    python .agents/skills/validation/clean-bloat/bloat_validator.py modules/animator/src/capabilities_brush_animator.py
"""

import ast
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


@dataclass
class BloatResult:
    file: str
    stubs: int = 0
    thin_wrappers: int = 0
    aliases: int = 0
    lines: int = 0
    details: List[str] = field(default_factory=list)


class BloatValidator:
    """Detect stubs, thin wrappers, and aliases in Python files."""

    def validate_file(self, filepath: str) -> BloatResult:
        path = Path(filepath)
        result = BloatResult(file=path.name)

        with open(path) as f:
            content = f.read()
            result.lines = len(content.splitlines())

        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            result.details.append(f"SYNTAX ERROR: {e}")
            return result

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                self._check_stub(node, result)
                self._check_thin_wrapper(node, result)
                self._check_alias(node, result)

        return result

    def _check_stub(self, node: ast.FunctionDef, result: BloatResult):
        """Check if function body is empty (..., pass, return None, return "")."""
        body = node.body
        if len(body) == 1:
            stmt = body[0]
            # ... or pass
            if isinstance(stmt, ast.Pass):
                result.stubs += 1
                result.details.append(f"  STUB: {node.name}() - pass")
            elif isinstance(stmt, ast.Constant) and stmt.value is ...:
                result.stubs += 1
                result.details.append(f"  STUB: {node.name}() - ...")
            # return None
            elif isinstance(stmt, ast.Return) and stmt.value is None:
                result.stubs += 1
                result.details.append(f"  STUB: {node.name}() - return None")
            # return ""
            elif isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Constant) and stmt.value.value == "":
                result.stubs += 1
                result.details.append(f"  STUB: {node.name}() - return \"\"")

    def _check_thin_wrapper(self, node: ast.FunctionDef, result: BloatResult):
        """Check if function just returns obj.attribute."""
        body = node.body
        if len(body) == 1 and isinstance(body[0], ast.Return):
            ret = body[0].value
            # return obj.attribute
            if isinstance(ret, ast.Attribute) and isinstance(ret.value, ast.Name):
                result.thin_wrappers += 1
                result.details.append(f"  THIN: {node.name}() - return obj.attr")
            # return isinstance(obj, Class)
            elif isinstance(ret, ast.Call) and hasattr(ret.func, 'id') and ret.func.id == 'isinstance':
                result.thin_wrappers += 1
                result.details.append(f"  THIN: {node.name}() - isinstance wrapper")

    def _check_alias(self, node: ast.FunctionDef, result: BloatResult):
        """Check if function is just an alias (name = Class.method)."""
        body = node.body
        if len(body) == 1 and isinstance(body[0], ast.Return):
            ret = body[0].value
            # return Class.method (same args)
            if isinstance(ret, ast.Attribute) and isinstance(ret.value, ast.Name):
                # Check if function args match attribute access pattern
                if len(node.args.args) == 0:  # No args = likely alias
                    result.aliases += 1
                    result.details.append(f"  ALIAS: {node.name}() - {ret.value.id}.{ret.attr}")

    def validate_directory(self, dirpath: str) -> List[BloatResult]:
        results = []
        path = Path(dirpath)

        if path.is_file():
            results.append(self.validate_file(str(path)))
        elif path.is_dir():
            for f in sorted(path.glob("*.py")):
                if f.name.startswith("capabilities_"):
                    results.append(self.validate_file(str(f)))
        return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python bloat_validator.py <file_or_directory>")
        sys.exit(1)

    target = sys.argv[1]
    validator = BloatValidator()
    results = validator.validate_directory(target)

    total_stubs = 0
    total_thin = 0
    total_aliases = 0
    all_clean = True

    for r in results:
        has_bloat = r.stubs > 0 or r.thin_wrappers > 0 or r.aliases > 0
        status = "⚠️" if has_bloat else "✅"

        if has_bloat:
            all_clean = False

        print(f"{status} {r.file:45s} | stubs={r.stubs} | thin={r.thin_wrappers} | aliases={r.aliases} | lines={r.lines}")

        for detail in r.details:
            print(detail)

        total_stubs += r.stubs
        total_thin += r.thin_wrappers
        total_aliases += r.aliases

    print()
    print(f"Total: {len(results)} files | stubs={total_stubs} | thin={total_thin} | aliases={total_aliases}")
    print()

    if all_clean:
        print("✅ CLEAN - No bloat detected")
        sys.exit(0)
    else:
        print("⚠️ BLOAT DETECTED - Review and remove")
        sys.exit(1)


if __name__ == "__main__":
    main()
