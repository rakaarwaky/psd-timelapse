#!/usr/bin/env python3
"""
fix_primitive_to_vo.py - Primitive to VO Validator
Location: .agents/skills/refactoring/fix-primitive-to-vo/

PURPOSE: Verify no raw primitives in signatures.
WHEN: Run AFTER replacing primitives with VOs.

USAGE:
    python .agents/skills/refactoring/fix-primitive-to-vo/fix_primitive_to_vo.py modules/animator/
"""

import ast
import sys
from pathlib import Path
from typing import List

PRIMITIVE_TYPES = {"int", "str", "float", "bool"}


def check_file(filepath: str) -> List[str]:
    violations = []
    
    with open(filepath) as f:
        source = f.read()
    
    tree = ast.parse(source)
    
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for arg in node.args.args:
                if arg.annotation:
                    if isinstance(arg.annotation, ast.Name) and arg.annotation.id in PRIMITIVE_TYPES:
                        violations.append(f"Line {node.lineno}: Primitive type '{arg.annotation.id}' in '{node.name}()' signature")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_primitive_to_vo.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Primitive to VO Validation Report")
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
