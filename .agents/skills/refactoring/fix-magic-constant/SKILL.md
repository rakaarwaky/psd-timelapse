---
name: fix-magic-constant
version: 1.0.0
category: refactoring
tags: [aes, magic, constant, aes405]
triggers:
  - "fix magic constant"
  - "replace hardcoded value"
dependencies: []
related:
  - fix-agent-di
---

# fix-magic-constant

Replace magic constants with named taxonomy constants.

## Purpose

Remove hardcoded `fps=24`, `project_key="PSDTL"` from agents and replace with named constants.

## When to Use

- Agent file has hardcoded literals
- Magic numbers or strings in business logic

## The Fundamental Question

> **"Is there a hardcoded literal?"**

If yes → **Replace with named constant**

## Workflow

1. Find magic constants in code
2. Create or find named constant in taxonomy
3. Replace magic with named constant

## Rules

- NO hardcoded literals in agent files
- All domain values MUST be named constants
- Constants MUST live in taxonomy_*_constant.py

## Verification

```bash
grep -n "= [0-9]\|\"[A-Z]\{4,\}\"" modules/*/src/agent_*.py
```
