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

## ⛔ ENFORCEMENT

- You MUST read code manually FIRST
- You MUST show analysis output BEFORE any script
- If you run script before manual check → TASK FAILED

# fix-surface-import

## Rules

- Surfaces MUST use aggregate contracts via DI
- Surfaces MUST NOT import capabilities or infrastructure directly

## Purpose

Prevent CLI/web controllers from importing capabilities/infrastructure directly.

## When to Use

- Surface file imports `capabilities_*` or `infrastructure_*`

## The Fundamental Question

> **"Does this surface import concrete classes?"**

If yes -> **Use aggregate contract via DI**

## Workflow

### Step 1: Find Forbidden Imports (MANUAL)

Read surface file, ask: Does it import capabilities_ or infrastructure_?

### Step 2: Replace with Aggregate Contract (MANUAL - edit code)

Change import to aggregate contract.

### Step 3: Wire via DI Container (MANUAL - edit code)

Wire dependencies through container.