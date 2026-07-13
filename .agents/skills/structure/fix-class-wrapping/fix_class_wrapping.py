#!/usr/bin/env python3
"""
fix_class_wrapping.py - Class Wrapping Validator
Location: .agents/skills/refactoring/fix-class-wrapping/

PURPOSE: Verify no module-level functions exist.
WHEN: Run AFTER wrapping functions in classes.

USAGE:
    python .agents/skills/refactoring/fix-class-wrapping/fix_class_wrapping.py modules/animator/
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
    
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.FunctionDef):
            if not node.name.startswith("_") or node.name == "__init__":
                violations.append(f"Line {node.lineno}: Module-level function '{node.name}()' - AES303")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_class_wrapping.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Class Wrapping Validation Report")
    print("=" * 60)
    
    for filepath in sorted(Path(target).glob("**/*.py")):
        if "__pycache__" in str(filepath) or "__init__" in str(filepath):
            continue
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
