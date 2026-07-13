#!/usr/bin/env python3
"""
fix_naming.py - Naming Validator
Location: .agents/skills/refactoring/fix-naming/

PURPOSE: Verify file naming conventions.
WHEN: Run AFTER renaming files.

USAGE:
    python .agents/skills/refactoring/fix-naming/fix_naming.py modules/animator/
"""

import re
import sys
from pathlib import Path
from typing import List

# Valid suffixes per layer
VALID_SUFFIXES = {
    "root": ["_container", "_entry"],
    "taxonomy": ["_vo", "_constant", "_entity", "_error", "_event", "_utility", "_helper"],
    "contract": ["_protocol", "_port", "_aggregate"],
    "capabilities": [],
    "infrastructure": [],
    "surfaces": ["_command", "_page", "_view"],
}


def get_layer(filename: str) -> str:
    for layer in ["root", "taxonomy", "contract", "capabilities", "infrastructure", "surfaces"]:
        if filename.startswith(layer + "_") or filename.startswith(layer + "/"):
            return layer
    return "unknown"


def check_file(filepath: str) -> List[str]:
    violations = []
    filename = Path(filepath).stem
    
    layer = get_layer(filename)
    
    if layer in VALID_SUFFIXES and VALID_SUFFIXES[layer]:
        has_valid_suffix = any(filename.endswith(suffix) for suffix in VALID_SUFFIXES[layer])
        if not has_valid_suffix:
            violations.append(f"Invalid suffix for {layer} layer: {filename}")
    
    if not re.match(r'^[a-z][a-z0-9_]*$', filename):
        violations.append(f"Name not lowercase: {filename}")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_naming.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Naming Validation Report")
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
