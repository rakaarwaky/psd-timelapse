---
trigger: always
description: "PSD Timelapse operational guide. Commands, architecture, conventions. When ambiguity exists, PRD.md is the authority."
---
# PSD Timelapse

## Quick Facts

```
INPUT  = .psd (Adobe Photoshop layer tree)
OUTPUT = .mp4 (H.264, 1920x1080, 30fps, CRF 18)
Python = >=3.14
```

## Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Rendering] → MP4
       planning      motion       assembly        encoding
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

### Servers

```bash
# API
cd modules/api && uvicorn src.main:app --reload

# MCP
cd modules/mcp && python -m src.mcp_server

# Frontend
cd packages/client-web && npm install && npm run dev

# Docker (all services)
docker compose up --build
```




## Skills (Use These)

The `.agents/skills/` directory contains guided workflows for common tasks:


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

## Common Mistakes

- **Running lint before finishing changes** — lint is a final verification, not a first step
- **Importing across peer layers** — capabilities and infrastructure must not import each other
- **Missing protocol implementation** — every `capabilities_` file must implement a `_protocol` contract
- **Using primitives in taxonomy** — entities/errors/events must use VOs, not raw types
- **Agent importing infrastructure** — agents coordinate via contracts, not concrete classes

## See Also


| Document                           | Role                                           |
| ------------------------------------ | ------------------------------------------------ |
| [PRD.md](PRD.md)                   | Product vision, feature matrix, output specs   |
| [RULES_AES.md](RULES_AES.md)       | 24 AES rules (naming, imports, roles, orphans) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, dependency direction        |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI reference                      |
| [README.md](README.md)             | Workspace structure, dev setup                 |
