#!/usr/bin/env python3
"""
fix_agent_di.py - Agent DI Validator
Location: .agents/skills/refactoring/fix-agent-di/

PURPOSE: Verify agent uses DI, not direct imports.
WHEN: Run AFTER fixing agent imports.

USAGE:
    python .agents/skills/refactoring/fix-agent-di/fix_agent_di.py modules/animator/
"""

import ast
import sys
from pathlib import Path
from typing import List


def check_agent(filepath: str) -> List[str]:
    violations = []
    
    with open(filepath) as f:
        source = f.read()
    
    tree = ast.parse(source)
    
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if "capabilities_" in node.module:
                violations.append(f"Line {node.lineno}: AES201 - Direct capabilities import")
            if "infrastructure_" in node.module:
                violations.append(f"Line {node.lineno}: AES201 - Direct infrastructure import")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_agent_di.py <directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Agent DI Validation Report")
    print("=" * 60)
    
    for filepath in sorted(Path(target).glob("**/agent_*.py")):
        violations = check_agent(str(filepath))
        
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
