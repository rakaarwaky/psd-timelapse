---
name: check-module-logic
version: 2.0.0
category: validation
tags: [aes, compliance, validation, agent, capabilities, infrastructure]
triggers:
  - "check module compliance"
  - "validate agent logic"
  - "check capabilities"
  - "verify infrastructure"
  - "aes compliance check"
dependencies: []
related:
  - fix_aes201_aes405_agent_contract
  - fix_aes201_capability_cross_import
  - fix_aes404_capabilities_infrastructure_mismatch
---

# check_module_logic

Validate AES layer compliance for ALL module files.

## Purpose

Scan and report violations across the three AES layers:
- **Agent** (`agent_*.py`) — Flow control ONLY
- **Capabilities** (`capabilities_*.py`) — Business logic, NO I/O
- **Infrastructure** (`infrastructure_*.py`) — I/O ONLY, NO business logic

## When to Use

- After modifying any `agent_*`, `capabilities_*`, or `infrastructure_*` file
- Before committing changes
- When running CI/CD checks
- When user asks to verify compliance

## Layer Rules

### Agent Layer (`agent_*.py`)

**Purpose:** Orchestration and pipeline execution.

| Allowed | Forbidden |
|---------|-----------|
| `for`, `while`, `async for` | Computation (`sum()`, `len()`, arithmetic) |
| `if/else`, `elif`, `match` | Business rules, domain logic |
| `try/except`, `raise` | File I/O (`open()`, `Path()`, `os.`) |
| `asyncio.wait_for`, `.sleep` | Network (`requests.`, `httpx.`) |
| Sequential statements | Database (`sqlite3.`, `asyncpg.`) |
| | Domain model definition (`@dataclass`) |
| | Direct import from `capabilities_*` |
| | Direct import from `infrastructure_*` |

### Capabilities Layer (`capabilities_*.py`)

**Purpose:** Business logic and domain rules.

| Allowed | Forbidden |
|---------|-----------|
| Business rules | File I/O (`open()`, `Path()`, `os.`) |
| Domain logic | Network (`requests.`, `httpx.`) |
| Calculations | Database (`sqlite3.`, `asyncpg.`) |
| Data transformation | Direct import from `infrastructure_*` |
| Validation logic | Direct import from `agent_*` |
| Domain model definition | |
| Protocol/ABC implementation | |

### Infrastructure Layer (`infrastructure_*.py`)

**Purpose:** External system integration.

| Allowed | Forbidden |
|---------|-----------|
| File I/O (`open()`, `Path()`) | Business rules |
| Network calls | Domain logic |
| Database operations | Calculations (should be in capabilities) |
| External API calls | Direct import from `agent_*` |
| Protocol implementation | Direct import from `capabilities_*` |

## Forbidden Import Patterns

```python
# Agent → Capabilities ❌
from modules.\w+.capabilities_\w+ import

# Agent → Infrastructure ❌
from modules.\w+.infrastructure_\w+ import

# Capabilities → Infrastructure ❌
from modules.\w+.infrastructure_\w+ import

# Capabilities → Agent ❌
from modules.\w+.agent_\w+ import

# Infrastructure → Agent ❌
from modules.\w+.agent_\w+ import

# Infrastructure → Capabilities ❌
from modules.\w+.capabilities_\w+ import
```

## Pattern Detection

### Computation (Forbidden in Agent)

```python
sum\(|len\(|min\(|max\(|abs\(|round\(|pow\(|sqrt\(
```

### I/O (Forbidden in Agent & Capabilities)

```python
open\(|\.read\(|\.write\(|\.exists\(|\.mkdir\(|\.unlink\(
Path\(|\.path\.
os\.path|os\.makedirs|os\.remove|os\.listdir|os\.environ
requests\.|httpx\.|aiohttp\.|urllib\.|socket\.
sqlite3\.|asyncpg\.|sqlalchemy\.|\.execute\(|\.fetchone\(|\.fetchall\(
```

### Business Logic (Forbidden in Agent & Infrastructure)

```python
if.*compliance|if.*validation|if.*business|if.*rule
```

## Scan Procedure

```bash
# Find all module files
find modules/ -name "*.py" -type f | grep -E "(agent_|capabilities_|infrastructure_)"
```

## Output Format

### Success

```
✅ modules/scripting/src/agent_scripting_orchestrator.py [Agent]
   - Flow Control: for, while, if/else ✓
   - No Computation ✓
   - No I/O ✓
   - No Forbidden Imports ✓
```

### Violations

```
❌ modules/animator/src/agent_animator_orchestrator.py [Agent]
   Line 85:  AES501 - Domain model definition (class)
   Line 255: AES501 - Computation (sum())
   Line 5:   AES201 - Forbidden import (capabilities_*)

Total: 3 violations
```

## Report Format

```
============================================================
  AES Module Logic Compliance Report
============================================================
  Project: modules/

  📁 modules/scripting/
     ✅ agent_scripting_orchestrator.py [Agent]
     ✅ capabilities_layer_pipeline.py [Capabilities]

  📁 modules/animator/
     ❌ agent_animator_orchestrator.py [Agent] — 13 violations

============================================================
  Summary:
  - Agent:       2 violations
  - Capabilities: 2 violations
  - Infrastructure: 0 violations
  - Total: 4 violations
============================================================
```

## Quick Script

```bash
#!/bin/bash
# check_module_logic.sh

for layer in agent capabilities infrastructure; do
    find modules/ -name "${layer}_*.py" -type f | while read f; do
        python3 -c "
import re, sys

def check(filepath, layer):
    with open(filepath) as f:
        lines = f.readlines()
    v = []
    for i, line in enumerate(lines, 1):
        if re.search(r'from modules\.\w+\.capabilities_\w+ import', line):
            if layer in ['agent', 'infrastructure']:
                v.append(f'Line {i}: AES201 - Forbidden import')
        if layer in ['agent', 'capabilities']:
            for p in [r'\bopen\(', r'\bPath\(', r'\bos\.']:
                if re.search(p, line):
                    v.append(f'Line {i}: AES503 - I/O')
        if layer == 'agent':
            for p in [r'\bsum\(', r'\blen\(', r'\bmin\(', r'\bmax\(']:
                if re.search(p, line):
                    v.append(f'Line {i}: AES501 - Computation')
    return v

violations = check(sys.argv[1], '$layer')
if violations:
    print(f'❌ {sys.argv[1]}')
    for v in violations: print(f'   {v}')
else:
    print(f'✅ {sys.argv[1]}')
" "$f"
    done
done
```

## See Also

- [INDEX.md](../INDEX.md) — Skills library overview
- [RULES_AES.md](../../RULES_AES.md) — AES rule definitions
- [ARCHITECTURE.md](../../ARCHITECTURE.md) — 7-layer hierarchy
