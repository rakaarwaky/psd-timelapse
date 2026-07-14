---
name: clean-bloat
version: 3.0.0
category: validation
tags: [aes, cleanup, bloat, stubs, thin-wrappers, mvp, boilerplate, facade]
triggers:
  - "clean bloat"
  - "remove stubs"
  - "remove thin wrappers"
  - "clean capabilities"
  - "mvp cleanup"
  - "check boilerplate facades"
  - "validate boilerplate"
  - "find facade boilerplate"
dependencies: []
related:
  - check-module-logic
---

## ⛔ ENFORCEMENT

- You MUST read code manually FIRST
- You MUST show analysis output BEFORE any script
- If you run script before manual check → TASK FAILED

# clean-bloat

## Rules

- Never remove real logic
- Always update protocol (remove abstract methods)
- Always update __init__ (remove exports)
- Always run lint after changes

## Purpose

Scan capability files for code that is NOT relevant to the FRD MVP scope.

## When to Use

- After refactoring capability modules
- Before committing capability changes
- When user asks to clean bloat from a module

## The Fundamental Question

Before keeping any function, ask:

> **"Why does this function need to exist?"**

If the answer is:
- "Because it was always there" -> **REMOVE**
- "Because it might be useful someday" -> **REMOVE**
- "Because it handles edge cases we don't have" -> **REMOVE**
- "Because it's required by FRD MVP" -> **KEEP**
- "Because it's called by a method that's required by FRD MVP" -> **KEEP**

## Detection Patterns

### Thin Wrappers (Remove)

```python
# Simple attribute return
def get_something(self, obj) -> float:
    return obj.attribute
# WHY: Direct attribute access is simpler. No logic added.

# isinstance check
def is_something(obj: object) -> bool:
    return isinstance(obj, SomeClass)
# WHY: isinstance() is already simple. Wrapper adds no value.

# Simple enum comparison
def should_force_X(hint: ActionHint) -> bool:
    return hint == ActionHint.X
# WHY: Comparison is already simple. Wrapper adds no value.

# Constant return
def get_constant() -> float:
    return SOME_CONSTANT
# WHY: Constant is already accessible. Wrapper adds no value.
```

### Stubs (Remove)

```python
def method() -> None: ...
def method() -> None: pass
def method() -> object: return None
def method() -> str: return ""
# WHY: Empty implementations provide no value.
```

### Duplicate Methods (Remove)

Same method in multiple capability files -- keep in the file that owns the logic.
WHY: Duplicates create maintenance burden. Single source of truth.

### Redundant Aliases (Remove)

```python
method_name = ClassName.method_name  # REMOVE
# WHY: Direct import is clearer. Aliases add indirection.
```

### Overengineered Patterns (Remove)

```python
# Temporal enforcer, circular dependency detection, etc.
# if NOT in FRD MVP -> REMOVE
# WHY: Complexity without clear MVP requirement is waste.
```

### Unimplemented Contract Abstractions (Remove)

```python
# Protocols with no concrete implementations
# WHY: Empty abstractions add no value.
```

## Workflow

### Step 1: Read FRD (MANUAL)

Read the FRD to understand MVP scope.

### Step 2: List Files (MANUAL)

List all capability/protocol files.

### Step 3: Analyze Each File (MANUAL)

For each file, ask "Why does each function need to exist?"

### Step 4: Mark for Removal (MANUAL)

If answer is not "required by FRD MVP" -> mark for removal.

### Step 5: Report (MANUAL)

Report per file -- show what to keep/remove.

### Step 6: Get Approval (MANUAL)

Get approval per file.

### Step 7: Execute Cleanup (MANUAL - edit code)

Remove bloat, update protocol, update __init__.

### Step 8: Verify (ONLY THEN run validator)

```bash
python .agents/skills/quality/clean-bloat/bloat_validator.py modules/animator
```