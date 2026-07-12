#!/bin/bash
# check_module_logic.sh - AES Module Logic Compliance Checker
# Location: .agents/skills/validation/check-module-logic/

set -e

MODULE_DIR="${1:-modules}"

echo "============================================================"
echo "  AES Module Logic Compliance Report"
echo "============================================================"
echo "  Project: $MODULE_DIR"
echo ""

total_violations=0

for layer in agent capabilities infrastructure; do
    echo "📁 Layer: $layer"
    find "$MODULE_DIR" -name "${layer}_*.py" -type f 2>/dev/null | while read f; do
        python3 -c "
import re, sys

def check(filepath, layer):
    with open(filepath) as f:
        lines = f.readlines()
    v = []
    for i, line in enumerate(lines, 1):
        # Agent/Capabilities cannot import from infrastructure
        if re.search(r'from modules\.\w+\.infrastructure_\w+ import', line):
            if layer in ['agent', 'capabilities']:
                v.append(f'Line {i}: AES201 - Forbidden import (infrastructure)')
        
        # Agent/Capabilities cannot import from agent (unless it's themselves)
        if re.search(r'from modules\.\w+\.agent_\w+ import', line):
            if layer == 'capabilities':
                v.append(f'Line {i}: AES201 - Forbidden import (agent)')
        
        # Agent cannot import from capabilities
        if re.search(r'from modules\.\w+\.capabilities_\w+ import', line):
            if layer == 'agent':
                v.append(f'Line {i}: AES201 - Forbidden import (capabilities)')
        
        # Infrastructure cannot import from capabilities or agent
        if layer == 'infrastructure':
            if re.search(r'from modules\.\w+\.capabilities_\w+ import', line):
                v.append(f'Line {i}: AES201 - Forbidden import (capabilities)')
            if re.search(r'from modules\.\w+\.agent_\w+ import', line):
                v.append(f'Line {i}: AES201 - Forbidden import (agent)')
        
        # I/O forbidden in agent and capabilities
        if layer in ['agent', 'capabilities']:
            for p in [r'\bopen\(', r'\bPath\(', r'\bos\.', r'\brequests\.', r'\bhttpx\.']:
                if re.search(p, line):
                    v.append(f'Line {i}: AES503 - I/O operation')
        
        # Computation forbidden in agent
        if layer == 'agent':
            for p in [r'\bsum\(', r'\blen\(', r'\bmin\(', r'\bmax\(', r'\babs\(', r'\bround\(']:
                if re.search(p, line):
                    v.append(f'Line {i}: AES501 - Computation')
        
        # Business logic forbidden in agent and infrastructure
        if layer in ['agent', 'infrastructure']:
            for p in [r'if.*compliance', r'if.*validation', r'if.*business', r'if.*rule']:
                if re.search(p, line, re.IGNORECASE):
                    v.append(f'Line {i}: AES502 - Business logic')
    
    return v

violations = check(sys.argv[1], '$layer')
if violations:
    print(f'   ❌ {sys.argv[1]}')
    for v in violations: print(f'      {v}')
else:
    print(f'   ✅ {sys.argv[1]}')
" "$f"
    done
done

echo ""
echo "============================================================"
echo "  Summary"
echo "============================================================"
