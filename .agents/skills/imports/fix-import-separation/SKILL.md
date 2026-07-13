---
name: fix-import-separation
version: 1.0.0
category: refactoring
tags: [aes, import, separation, shared, taxonomy, aes201, aes501]
triggers:
  - "fix import separation"
  - "shared types"
  - "cross capability import"
dependencies: []
related:
  - fix-capability-structure
  - module_logic_validator
---
# fix-import-separation

Fix import violations by moving shared types to shared module and using protocols.

## Purpose

Fix violations where shared types are imported from wrong modules (AES501) or capability imports from another capability (AES201).

## When to Use

- Multiple modules import same type from different places
- Capability imports from another capability
- Shared types are embedded in capability layer

## The Fundamental Question

> **"Where should this type live?"**

If shared across modules → **modules/shared/src/**
If used by one capability only → **keep in capability**

## Workflow

1. Find shared types imported from wrong places
2. Move to `modules/shared/src/<domain>/taxonomy_*_vo.py`
3. For cross-capability imports → create protocol in shared
4. Update all imports
5. Run `fix_import_separation.py` to verify

## Rules

- Shared VOs/constants MUST live in modules/shared/src/
- Capabilities MUST NOT import from other capabilities
- Use protocols for cross-capability dependencies

## Verification

```bash
python .agents/skills/refactoring/fix-import-separation/fix_import_separation.py modules/
```
