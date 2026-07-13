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

## Steps

1. Find primitives in signatures
2. Create or use existing VO
3. Replace primitive with VO
