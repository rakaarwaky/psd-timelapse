---
name: fix-naming
version: 1.0.0
category: refactoring
tags: [aes, naming, aes101, aes102]
triggers:
  - "fix naming"
  - "rename file"
  - "naming compliance"
dependencies: []
related:
  - module_logic_validator
---

# fix-naming

Fix file naming to follow AES101/AES102 conventions.

## Purpose

Rename files to follow `prefix_concept_suffix` pattern with correct layer suffix.

## When to Use

- File name doesn't follow convention
- Wrong suffix for layer type

## The Fundamental Question

> **"Does this file name follow the pattern?"**

Pattern: `prefix_concept_suffix.py`

## Workflow

1. Check current name against rules
2. Rename via `git mv`
3. Update all imports
4. Run `fix_naming.py` to verify

## Rules

| Layer | Pattern | Suffix |
|-------|---------|--------|
| root | `root_*_container.py` | `_container` |
| taxonomy | `taxonomy_*_vo.py` | `_vo`, `_constant` |
| contract | `contract_*_protocol.py` | `_protocol`, `_port` |
| capabilities | `capabilities_*.py` | (no forbidden) |
| infrastructure | `infrastructure_*.py` | adapter suffix |

## Verification

```bash
python .agents/skills/refactoring/fix-naming/fix_naming.py modules/
```
