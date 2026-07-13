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

## Rule

Surfaces MUST use aggregate contracts via DI, never direct imports.

## Steps

1. Find forbidden imports
2. Replace with aggregate contract import
3. Wire via DI container
