#!/usr/bin/env python3
"""
fix_magic_constant.py - Magic Constant Validator
Location: .agents/skills/refactoring/fix-magic-constant/

PURPOSE: Verify no magic constants in code.
WHEN: Run AFTER replacing magic constants.

USAGE:
    python .agents/skills/refactoring/fix-magic-constant/fix_magic_constant.py modules/animator/
"""

import re
import sys
from pathlib import Path
from typing import List

# Patterns that indicate magic constants
PATTERNS = [
    (r'=\s*\d{2,}', "Numeric literal"),
    (r'=\s*"[A-Z]{4,}"', "String constant"),
    (r'=\s*\'[A-Z]{4,}\'', "String constant"),
]


def check_file(filepath: str) -> List[str]:
    violations = []
    
    with open(filepath) as f:
        lines = f.readlines()
    
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("def ") or stripped.startswith("class "):
            continue
        
        for pattern, desc in PATTERNS:
            if re.search(pattern, line):
                violations.append(f"Line {i}: Magic constant - {desc}")
                break
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_magic_constant.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Magic Constant Validation Report")
    print("=" * 60)
    
    for filepath in sorted(Path(target).glob("**/*.py")):
        if "__pycache__" in str(filepath):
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
