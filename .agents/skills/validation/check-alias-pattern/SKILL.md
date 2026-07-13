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

Validate module-level static method aliasing ("alias pattern") across the workspace to ensure it correctly bridges the pythonic import requirements with the `AES303` linter rule.

## Purpose

Detect cases where functions are defined inside a class as `@staticmethod` to  `AES303` (Mandatory Definition: at least one class/struct/enum per file), and ensure they are all **correctly and completely aliased** at the module level (e.g., `foo = ClassName.foo`). This allows other modules to import them directly, maintaining clean Pythonic aesthetics without violating strict architecture rules.

## When to Use

- When reviewing a module's capability file for structural completeness and export safety.
- Before committing changes to verify that all static methods have matching module-level alias assignments.
- During general architecture sanity checks.

## How It Works

Runs a Python AST scanner (`check_alias_pattern.py`) over a target file or directory. The scanner:

1. Gathers all `@staticmethod` definitions inside classes.
2. Checks that a module-level alias is assigned for every static method.
3. Highlights any static methods that are missing their corresponding aliases, providing clean code recommendations.
