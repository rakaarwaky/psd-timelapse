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

## Steps

1. Find magic constants
2. Create or find named constant in taxonomy
3. Replace magic with named constant
