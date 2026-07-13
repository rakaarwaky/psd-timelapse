---
name: check-alias-pattern
version: 1.0.0
category: validation
tags: [aes, compliance, validation, refactoring, aliasing]
triggers:
  - "check alias pattern"
  - "validate capability aliases"
  - "check static method aliases"
  - "find capability boilerplate"
dependencies: []
related: []
---

# check_alias_pattern

Find and validate module-level static method aliasing ("alias pattern") across the workspace and suggest cleaner Pythonic refactoring.

## Purpose

Detect cases where functions are defined inside a class as `@staticmethod` and then aliased at the module level (e.g., `foo = ClassName.foo`). Provide recommendations to convert these into clean, class-less, module-level functions.

## When to Use

- When reviewing a module's capability file for structural cleanliness.
- Before refactoring module capabilities to match clean Pythonic standards.
- During general architecture sanity checks.

## How It Works

Runs a Python AST scanner (`check_alias_pattern.py`) over a target file or directory. The scanner identifies:
1. Classes containing only `@staticmethod` methods.
2. Module-scope assignments where the value is an attribute access on a class (e.g. `Alias = Class.method`).
3. Matching aliases that link directly to these static methods.

It then prints a clean report listing all occurrences and shows code diffs for refactoring them to pure module functions.
