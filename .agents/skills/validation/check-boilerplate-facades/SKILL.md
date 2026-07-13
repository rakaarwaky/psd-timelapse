---
name: check-boilerplate-facades
version: 1.0.0
category: validation
tags: [aes, compliance, validation, refactoring, boilerplate, facade]
triggers:
  - "check boilerplate facades"
  - "validate boilerplate"
  - "find facade boilerplate"
dependencies: []
related: []
---

# check_boilerplate_facades

Find and validate redundant facade classes, pass-through property readers, and forwarding functions to eliminate boilerplate code from the codebase.

## Purpose

Detect and recommend refactoring for:
1. **Pass-Through / Getter Classes:** Classes whose methods only access and return fields of an input object without executing any domain logic (e.g. `return obj.attribute`).
2. **Simple Forwarding Functions:** Functions or methods that simply delegate to another function with matching/equivalent parameters (e.g. `return other_func(*args)`).
3. **Boilerplate Facades:** Classes or files that only exist to re-export/re-wrap capabilities without adding concrete functionality.

## When to Use

- During code audits to reduce code volume and unnecessary architectural layers.
- When cleaning up interface adapters that serve as direct pass-throughs.
- To enforce Pythonic simplicity over complex class-based getter wrappers.

## How It Works

Runs the Python AST scanner (`check_boilerplate_facades.py`) over a target directory or file. The scanner analyses function AST nodes to determine:
- If a method body consists only of a `return` statement accessing an attribute of a parameter.
- If a method body consists only of a call to another function using the same argument list.
- If a class is comprised entirely of such boilerplate functions.
