---
name: fix-bypass-comments
version: 1.0.0
category: refactoring
tags: [aes, bypass, comments, aes304]
triggers:
  - "fix bypass comments"
  - "remove noqa"
  - "remove type ignore"
dependencies: []
related:
  - module_logic_validator
---

# fix-bypass-comments

Remove bypass comments and fix root cause.

## Purpose

Remove `type: ignore`, `noqa`, `unwrap()` and fix the underlying issue.

## When to Use

- File has bypass comments

## Patterns to Remove

- `# type: ignore`
- `# noqa`
- `unwrap()`
- Empty `pass` blocks

## Steps

1. Find bypass comments
2. Fix underlying type/error
3. Remove the bypass comment
