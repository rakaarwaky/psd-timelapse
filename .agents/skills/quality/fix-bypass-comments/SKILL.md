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

## The Fundamental Question

> **"Is there a bypass comment?"**

If yes → **Fix root cause and remove comment**

## Workflow

1. Find bypass comments
2. Fix underlying type/error
3. Remove the bypass comment
4. Run `fix_bypass_comments.py` to verify

## Rules

- NO `# type: ignore` allowed
- NO `# noqa` allowed
- NO `unwrap()` allowed
- Fix the root cause instead

## Verification

```bash
python .agents/skills/refactoring/fix-bypass-comments/fix_bypass_comments.py modules/
```
