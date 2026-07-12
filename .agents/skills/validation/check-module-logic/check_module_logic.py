#!/usr/bin/env python3
"""
check_module_logic.py - AES Module Logic Compliance Checker
Location: .agents/skills/validation/check-module-logic/
"""

import re
import sys
from pathlib import Path


def check_file(filepath: str, layer: str) -> list[str]:
    """Check a single file for AES violations."""
    violations = []
    
    with open(filepath) as f:
        lines = f.readlines()
    
    for i, line in enumerate(lines, 1):
        # Agent/Capabilities cannot import from infrastructure
        if re.search(r'from modules\.\w+\.infrastructure_\w+ import', line):
            if layer in ['agent', 'capabilities']:
                violations.append(f'Line {i}: AES201 - Forbidden import (infrastructure)')
        
        # Capabilities cannot import from agent
        if re.search(r'from modules\.\w+\.agent_\w+ import', line):
            if layer == 'capabilities':
                violations.append(f'Line {i}: AES201 - Forbidden import (agent)')
        
        # Agent cannot import from capabilities
        if re.search(r'from modules\.\w+\.capabilities_\w+ import', line):
            if layer == 'agent':
                violations.append(f'Line {i}: AES201 - Forbidden import (capabilities)')
        
        # Infrastructure cannot import from capabilities or agent
        if layer == 'infrastructure':
            if re.search(r'from modules\.\w+\.capabilities_\w+ import', line):
                violations.append(f'Line {i}: AES201 - Forbidden import (capabilities)')
            if re.search(r'from modules\.\w+\.agent_\w+ import', line):
                violations.append(f'Line {i}: AES201 - Forbidden import (agent)')
        
        # I/O forbidden in agent and capabilities
        if layer in ['agent', 'capabilities']:
            for pattern in [r'\bopen\(', r'\bPath\(', r'\bos\.', r'\brequests\.', r'\bhttpx\.']:
                if re.search(pattern, line):
                    violations.append(f'Line {i}: AES503 - I/O operation')
                    break
        
        # Computation forbidden in agent
        if layer == 'agent':
            for pattern in [r'\bsum\(', r'\blen\(', r'\bmin\(', r'\bmax\(', r'\babs\(', r'\bround\(']:
                if re.search(pattern, line):
                    violations.append(f'Line {i}: AES501 - Computation')
                    break
        
        # Business logic forbidden in agent and infrastructure
        if layer in ['agent', 'infrastructure']:
            for pattern in [r'if.*compliance', r'if.*validation', r'if.*business', r'if.*rule']:
                if re.search(pattern, line, re.IGNORECASE):
                    violations.append(f'Line {i}: AES502 - Business logic')
                    break
    
    return violations


def main():
    module_dir = sys.argv[1] if len(sys.argv) > 1 else 'modules'
    
    print("=" * 60)
    print("  AES Module Logic Compliance Report")
    print("=" * 60)
    print(f"  Project: {module_dir}")
    print()
    
    for layer in ['agent', 'capabilities', 'infrastructure']:
        print(f"📁 Layer: {layer}")
        pattern = f"{module_dir}/**/{layer}_*.py"
        
        for filepath in sorted(Path(module_dir).glob(f"**/{layer}_*.py")):
            violations = check_file(str(filepath), layer)
            if violations:
                print(f"   ❌ {filepath}")
                for v in violations:
                    print(f"      {v}")
            else:
                print(f"   ✅ {filepath}")
        print()
    
    print("=" * 60)
    print("  Summary")
    print("=" * 60)


if __name__ == '__main__':
    main()
