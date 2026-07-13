#!/usr/bin/env python3
"""
fix_surface_import.py - Surface Import Validator
Location: .agents/skills/refactoring/fix-surface-import/

PURPOSE: Verify surfaces don't import concrete classes.
WHEN: Run AFTER fixing surface imports.

USAGE:
    python .agents/skills/refactoring/fix-surface-import/fix_surface_import.py modules/animator/
"""

import ast
import sys
from pathlib import Path
from typing import List


def check_file(filepath: str) -> List[str]:
    violations = []
    
    with open(filepath) as f:
        source = f.read()
    
    tree = ast.parse(source)
    
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if "capabilities_" in node.module:
                violations.append(f"Line {node.lineno}: Surface imports capabilities")
            if "infrastructure_" in node.module:
                violations.append(f"Line {node.lineno}: Surface imports infrastructure")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_surface_import.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Surface Import Validation Report")
    print("=" * 60)
    
    for filepath in sorted(Path(target).glob("**/surfaces_*.py")):
        violations = check_file(str(filepath))
        
        if violations:
            print(f"❌ {filepath.name}")
            for v in violations:
                print(f"   {v}")
            all_violations += len(violations)
        else:
            print(f"✅ {filepath.name}")
    
    print()
    print(f"Total Violations: {all_violations}")
    print("=" * 60)
    
    sys.exit(1 if all_violations > 0 else 0)


if __name__ == "__main__":
    main()
