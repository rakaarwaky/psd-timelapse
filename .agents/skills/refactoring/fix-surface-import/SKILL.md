---
name: fix-surface-import
version: 1.0.0
category: refactoring
tags: [aes, surface, import, aes201]
triggers:
  - "fix surface import"
  - "surface import violation"
dependencies: []
related:
  - module_logic_validator
---

# fix-surface-import

Fix surfaces importing concrete classes instead of using DI.

## Purpose

Prevent CLI/web controllers from importing capabilities/infrastructure directly.

## When to Use

- Surface file imports `capabilities_*` or `infrastructure_*`

## The Fundamental Question

> **"Does this surface import concrete classes?"**

If yes → **Use aggregate contract via DI**

## Workflow

1. Find forbidden imports in surface files
2. Replace with aggregate contract import
3. Wire via DI container

## Rules

- Surfaces MUST use aggregate contracts via DI
- Surfaces MUST NOT import capabilities or infrastructure directly

## Verification

```bash
grep -n "from modules.*capabilities_" modules/*/src/surfaces_*.py
grep -n "from modules.*infrastructure_" modules/*/src/surfaces_*.py
```
