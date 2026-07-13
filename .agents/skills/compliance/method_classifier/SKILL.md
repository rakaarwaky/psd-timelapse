---
name: method_classifier
version: 1.0.0
category: validation
tags: [aes, classification, public, helper, utility, capabilities, infrastructure]
triggers:
  - "classify methods"
  - "check method order"
  - "validate public helper utility"
  - "align capabilities"
dependencies: []
related:
  - clean-bloat
  - module_logic_validator
---

# method_classifier

Classify methods in capabilities/infrastructure as Public, Helper, or Utility.

## Purpose

Determine which methods SHOULD be called by the agent orchestrator, and ensure proper ordering and classification.

## When to Use

- After adding new methods to capabilities/infrastructure
- Before committing capability changes
- When user asks to classify methods

## The Fundamental Question

Before classifying any method, ask:

> **"Should this method be called by the agent?"**

If the answer is:
- "Yes, it's part of core workflow" → **Public**
- "It supports a Public method" → **Helper**
- "It's a stateless domain-agnostic tool" → **Utility**
- "No, it's not needed" → **Remove** (use clean-bloat)

## Classification Rules

- **[Public]**: Method that SHOULD be called by the agent orchestrator
- **[Helper]**: Method that supports a Public method
- **[Utility]**: Stateless, domain-agnostic mathematical or formatting tool

## Workflow

1. List all methods in the file
2. For each method, ask "Should this be called by the agent?"
3. Classify as Public/Helper/Utility
4. Check ordering (Public above Helper above Utility)
5. Add classification comments
6. Run `method_classifier.py` to verify
7. If violations found → fix and re-run

## Ordering Rule

**Public** methods MUST be above **Helper** methods, which MUST be above **Utility** methods.

```python
class MyCapability:
    # [Public] Core workflow
    @staticmethod
    def public_method() -> Result: ...

    # [Helper] Supports public
    @staticmethod
    def helper_method() -> Data: ...

    # [Utility] Stateless tool
    @staticmethod
    def utility_method() -> str: ...
```

## Usage (Validator)

```bash
# Check single file
python .agents/skills/validation/method_classifier/method_classifier.py modules/animator/src/capabilities_brush_animator.py

# Check entire module
python .agents/skills/validation/method_classifier/method_classifier.py modules/animator/
```
