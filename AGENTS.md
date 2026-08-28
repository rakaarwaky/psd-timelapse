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
PSD → [Scripting] → [Animator] → [Compositor] → [System] → MP4
       planning      motion       assembly    Log job queue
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
cd packages/client-web && npm test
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


The `.agents/skills/` directory contains guided workflows for common 


| Category   | Skill                      | Use When                               |
| ------------ | ---------------------------- | ---------------------------------------- |
| Structure  | `fix-naming`               | File name doesn't follow AES pattern   |
| Structure  | `fix-class-wrapping`       | File has module-level functions        |
| Imports    | `fix-cross-import`         | Capabilities imports from capabilities |
| Imports    | `fix-agent-di`             | Agent imports concrete classes         |
| Imports    | `fix-surface-import`       | Surface imports capabilities           |
| Quality    | `clean-bypass-comments`    | File has`noqa`, `type: ignore`         |
| Quality    | `fix-magic-constant`       | Hardcoded values in code               |
| Compliance | `module_logic_validator`   | After modifying any file               |
| Compliance | `lint-arwaky-cli`          | Before committing                      |
| Testing    | `create-module-test-suite` | Adding tests to module                 |


## See Also


| Document                           | Role                                           |
| ------------------------------------ | ------------------------------------------------ |
| [PRD.md](PRD.md)                   | Product vision, feature matrix, output specs   |
| [RULES_AES.md](RULES_AES.md)       | 24 AES rules (naming, imports, roles, orphans) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, dependency direction        |
| [DEBUGGING.md](DEBUGGING.md)       | Diagnostic commands, safe-area and geometry debug |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI reference                      |
| [README.md](README.md)             | Workspace structure, dev setup                 |
