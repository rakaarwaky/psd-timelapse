---
name: check-boilerplate-facades
version: 2.0.0
category: validation
tags: [aes, compliance, validation, refactoring, boilerplate, facade, meaningless]
triggers:
  - "check boilerplate facades"
  - "validate boilerplate"
  - "find facade boilerplate"
  - "detect meaningless features"
dependencies: []
related: []
---

# check_boilerplate_facades

Find and validate redundant facade classes, empty stubs, unimplemented abstractions, and forwarding functions to eliminate meaningless/unused features from the codebase.

## Purpose

Detect and recommend refactoring for:
1. **Empty / Stub Elements:** Functions or methods containing only `...`, `pass`, or `raise NotImplementedError` in active logic directories.
2. **Unimplemented Contract Abstractions:** Classes or protocols defined in the shared contract layers (`contract_*.py`) that have no concrete implementations in the active codebase.
3. **Simple Forwarding Functions:** Functions or methods that simply delegate to another function with matching/equivalent parameters, outside of contract port interfaces.

## When to Use

- During code audits to reduce code volume and eliminate meaningless stub features.
- Before refactoring to identify unimplemented abstractions that can be pruned or finished.
- To enforce simplicity over complex, empty layer structures.

## How It Works

Runs the Python AST scanner (`check_boilerplate_facades.py`) over a target directory or file. The scanner analyses function AST nodes to determine:
- If a method body consists only of stubs (`...`, `pass`, or `NotImplementedError`).
- If a contract class is not subclassed or implemented by any concrete class in the implementation files.
