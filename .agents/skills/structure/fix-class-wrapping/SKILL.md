---
name: fix-class-wrapping
version: 1.0.0
category: refactoring
tags: [aes, class, wrapping, aes303]
triggers:
  - "fix class wrapping"
  - "wrap functions in class"
dependencies: []
related:
  - module_logic_validator
---

# fix-class-wrapping

Wrap module-level functions into classes.

## Purpose

Ensure all code lives within class scope (AES303).

## When to Use

- File has module-level `def` outside any class

## The Fundamental Question

> **"Are there standalone functions?"**

If yes → **Wrap into class**

## Workflow

1. Find module-level functions
2. Wrap into class (static methods if needed)
3. Verify no standalone functions remain
4. Run `fix_class_wrapping.py` to verify

## Rules

- ALL functions must be inside a class
- No module-level `def` statements

## Verification

```bash
python .agents/skills/refactoring/fix-class-wrapping/fix_class_wrapping.py modules/
```
