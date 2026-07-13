#!/usr/bin/env python3
"""
fix_import_separation.py - Import Separation Validator
Location: .agents/skills/refactoring/fix-import-separation/

PURPOSE: Verify no cross-capability imports.
WHEN: Run AFTER fixing import violations.

USAGE:
    python .agents/skills/refactoring/fix-import-separation/fix_import_separation.py modules/animator/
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
            if "capabilities_" in node.module and "capabilities_" in filepath:
                violations.append(f"Line {node.lineno}: AES201 - Cross-capability import")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_import_separation.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Import Separation Validation Report")
    print("=" * 60)
    
    for filepath in sorted(Path(target).glob("**/capabilities_*.py")):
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
