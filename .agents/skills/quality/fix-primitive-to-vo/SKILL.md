---
name: fix-primitive-to-vo
version: 1.0.0
category: refactoring
tags: [aes, primitive, vo, aes401, aes402]
triggers:
  - "fix primitive to vo"
  - "replace primitive with vo"
dependencies: []
related:
  - fix-import-separation
---

# fix-primitive-to-vo

Replace primitives with domain Value Objects.

## Purpose

Replace `str`, `int`, `float`, `bool` in entity fields and contract signatures with validated VOs.

## When to Use

- Method signature has raw primitives
- Entity field uses primitive type

## The Fundamental Question

> **"Is this a raw primitive?"**

If yes → **Replace with domain VO**

## Workflow

1. Find primitives in signatures/entity fields
2. Create or find existing VO
3. Replace primitive with VO
4. Run `fix_primitive_to_vo.py` to verify

## Rules

- Entity fields MUST use VOs, not primitives
- Contract signatures MUST use VOs
- VOs MUST validate on construction

## Verification

```bash
python .agents/skills/refactoring/fix-primitive-to-vo/fix_primitive_to_vo.py modules/
```
