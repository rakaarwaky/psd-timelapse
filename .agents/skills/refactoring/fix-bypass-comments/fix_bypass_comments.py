#!/usr/bin/env python3
"""
fix_bypass_comments.py - Bypass Comments Validator
Location: .agents/skills/refactoring/fix-bypass-comments/

PURPOSE: Verify no bypass comments remain.
WHEN: Run AFTER fixing bypass comments.

USAGE:
    python .agents/skills/refactoring/fix-bypass-comments/fix_bypass_comments.py modules/animator/
"""

import re
import sys
from pathlib import Path
from typing import List


PATTERNS = [
    r'#\s*type:\s*ignore',
    r'#\s*noqa',
    r'\.unwrap\(\)',
    r'\.expect\(',
]


def check_file(filepath: str) -> List[str]:
    violations = []
    
    with open(filepath) as f:
        lines = f.readlines()
    
    for i, line in enumerate(lines, 1):
        for pattern in PATTERNS:
            if re.search(pattern, line):
                violations.append(f"Line {i}: Bypass comment found")
                break
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_bypass_comments.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Bypass Comments Validation Report")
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
