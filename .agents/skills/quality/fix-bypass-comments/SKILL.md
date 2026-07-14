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

## ⛔ ENFORCEMENT

- You MUST read code manually FIRST
- You MUST show analysis output BEFORE any script
- If you run script before manual check → TASK FAILED

# fix-bypass-comments

## Rules

- NO `# type: ignore` allowed
- NO `# noqa` allowed
- NO `unwrap()` allowed
- Fix the root cause instead

## Purpose

Remove `type: ignore`, `noqa`, `unwrap()` and fix the underlying issue.

## When to Use

- File has bypass comments

## The Fundamental Question

> **"Is there a bypass comment?"**

If yes -> **Fix root cause and remove comment**

## Workflow

### Step 1: Find Bypass Comments (MANUAL)

Read code and find bypass comments.

### Step 2: Fix Root Cause (MANUAL - edit code)

Fix underlying type/error.

### Step 3: Remove Comment (MANUAL - edit code)

Remove the bypass comment.

### Step 4: Verify (ONLY THEN run validator)

```bash
python .agents/skills/quality/fix-bypass-comments/fix_bypass_comments.py modules/animator
```