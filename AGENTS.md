---
trigger: always
description: "PSD Timelapse operational guide. Commands, architecture, conventions. When ambiguity exists, PRD.md is the authority."
---
# PSD Timelapse

## Quick Facts

```
INPUT  = .psd (Adobe Photoshop layer tree)
OUTPUT = .mp4 (H.264, 1080x1920, 30fps, CRF 18)
Python = >=3.14
```

## Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Renderer] → MP4
       planning      motion       scene graph    raster/encode
                 (orchestrated by System Controller)
```

## Commands

### Tests

```bash
# Single module
cd modules/scripting && pytest

# All modules
pytest modules/

# Single test file
cd modules/scripting && pytest tests/unit/test_foo.py

# Frontend
cd packages/dashboard && npm test
```

### Lint (run AFTER code changes, not first)

```bash
# AES compliance — checks naming, imports, roles, orphans
lint-arwaky-cli scan modules/

# Auto-fix
lint-arwaky-cli fix modules/

# Preview fixes without applying
lint-arwaky-cli fix modules/ --dry-run

# Python linting
ruff check modules/ && mypy modules/
```

The `.agents/skills/` directory contains guided workflows for common development tasks:

| Category   | Skill                        | Use When                                        |
| ---------- | ---------------------------- | ----------------------------------------------- |
| Creation   | `create-taxonomy-python`     | Creating domain VOs, entities, errors, events   |
| Creation   | `create-contract-python`     | Creating pure ABC protocols or aggregates       |
| Creation   | `create-utility-python`      | Creating stateless standalone functions         |
| Creation   | `create-capabilities-python` | Creating business logic or external adapters    |
| Creation   | `create-agent-python`        | Creating orchestrator agent layer files         |
| Creation   | `create-surface-python`      | Creating smart, utility, or passive surfaces    |
| Creation   | `create-root-python`         | Creating container or entry composition root    |
| Testing    | `create-test-python`         | Adding unit, contract, integration, or E2E tests|
| Docs       | `add-docs-python`            | Adding docstrings, type hints, PRD/FRD docs     |
| Quality    | `fix-bypass-python`          | Resolving `type: ignore` or `noqa` bypasses     |
| Quality    | `cleanup-consolidate-python` | Dead code cleanup and module consolidation      |
| Compliance | `lint-arwaky-python`         | Validating AES compliance and layer rules       |
| Review     | `role-architect`             | Architectural review (7-layer AES boundaries)   |
| Review     | `role-business-analyst`      | Requirements, flow, testability, FRD trace      |
| Review     | `role-tech-lead`             | Security, performance, error handling, SOLID    |
| Review     | `role-quality-analysis`      | QA verification before merge                    |
| Execution  | `role-fullstack-developer`   | Plan implementation and verification            |

## See Also

| Document                           | Role                                              |
| ---------------------------------- | ------------------------------------------------- |
| [PRD.md](PRD.md)                   | Product vision, feature matrix, output specs      |
| [RULES_AES.md](.agents/rules/RULES_AES.md) | 24 AES rules (naming, imports, roles, orphans)|
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, dependency direction           |
| [DEBUGGING.md](DEBUGGING.md)       | Diagnostic commands, safe-area and geometry debug |
| [TEST.md](TEST.md)                 | Testing guide & acceptance matrix                 |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI reference                         |
| [README.md](README.md)             | Workspace structure, dev setup                    |

