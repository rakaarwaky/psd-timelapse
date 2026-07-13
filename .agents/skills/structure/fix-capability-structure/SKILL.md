---
name: fix-capability-structure
version: 1.0.0
category: refactoring
tags: [aes, capability, protocol, structure, aes403, aes404]
triggers:
  - "fix capability structure"
  - "create protocol"
  - "capability missing protocol"
dependencies: []
related:
  - clean-bloat
  - module_logic_validator
---

# fix-capability-structure

Ensure capability files follow proper structure: 1 class = 1 protocol = no I/O.

## Purpose

Fix violations where capability class doesn't inherit protocol ABC (AES403) or file contains mixed business logic + I/O (AES404).

## When to Use

- Adding new capability file
- Capability class has no protocol
- File contains both business logic and I/O

## The Fundamental Question

> **"Is this file pure business logic?"**

If yes → **capabilities_*.py + inherit protocol**
If no (has I/O) → **split into infrastructure_*.py**

## Workflow

1. Analyze file for mixed responsibilities
2. If pure business logic → create/find protocol, inherit it
3. If mixed → split into capabilities + infrastructure
4. Ensure ALL methods are in protocol
5. Run `fix_capability_structure.py` to verify

## Rules

- Capabilities: ZERO I/O, must inherit protocol, ALL methods in protocol
- Infrastructure: ZERO business logic, must inherit port
- One capability class = one protocol file

## Verification

```bash
python .agents/skills/refactoring/fix-capability-structure/fix_capability_structure.py modules/
python .agents/skills/validation/module_logic_validator/module_logic_validator.py modules/
```
