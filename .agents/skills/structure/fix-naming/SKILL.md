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

```
MANUAL CHECK -> FIX -> VALIDATOR (only at the end)
```

### Step 1: Check Current Name (MANUAL)

Compare file name against naming rules.

### Step 2: Rename File (MANUAL)

Use `git mv` to rename file.

### Step 3: Update All Imports (MANUAL)

Update all files that import from this file.

### Step 4: Verify (ONLY THEN run validator)

```bash
python .agents/skills/structure/fix-naming/fix_naming.py modules/animator
```

**DO NOT run validator in Step 1-3!**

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
python .agents/skills/structure/fix-naming/fix_naming.py modules/
```