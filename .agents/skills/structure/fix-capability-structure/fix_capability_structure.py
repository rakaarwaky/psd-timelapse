#!/usr/bin/env python3
"""
fix_capability_structure.py - Capability Structure Validator
Location: .agents/skills/refactoring/fix-capability-structure/

PURPOSE: Verify capabilities inherit protocol and have no I/O.
WHEN: Run AFTER fixing capability structure.

USAGE:
    python .agents/skills/refactoring/fix-capability-structure/fix_capability_structure.py modules/animator/
"""

import ast
import sys
from pathlib import Path
from typing import List

IO_PATTERNS = ["open(", "Path(", "os.", "requests.", "httpx.", "sqlite3."]


def check_file(filepath: str) -> List[str]:
    violations = []
    
    with open(filepath) as f:
        source = f.read()
    
    tree = ast.parse(source)
    
    # Check for protocol inheritance
    has_protocol = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                if isinstance(base, ast.Name) and "Protocol" in base.id:
                    has_protocol = True
                elif isinstance(base, ast.Attribute) and "Protocol" in base.attr:
                    has_protocol = True
    
    if not has_protocol:
        violations.append("Missing protocol inheritance (AES403)")
    
    # Check for I/O
    for i, line in enumerate(source.splitlines(), 1):
        for pattern in IO_PATTERNS:
            if pattern in line:
                violations.append(f"Line {i}: I/O operation found (AES404)")
                break
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_capability_structure.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Capability Structure Validation Report")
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
