---
trigger: always
description: "Single source of truth for PSD Timelapse. AES architecture, core mechanics, conventions, and agent instructions. Aligned with PRD v2.0.0."
---
# PSD Timelapse -- Agentic Engineering System (AES)

## CRITICAL INSTRUCTION

Every action MUST reference this document. When ambiguity exists, PRD.md is the authority.
This document is the operational contract — PRD.md is the strategic contract.

---

## Project Identity

```
INPUT  = .psd (Adobe Photoshop layer tree)
OUTPUT = .mp4 (H.264, 1920x1080, 30fps, CRF 18)
PURPOSE = Transform static PSD into cinematic process video.
```

Core Insight:
  Every PSD already contains the complete history in its layer structure.
  We do not record the process -- we reconstruct it.

---

## Execution

### Tests

```bash
# Per module
cd modules/scripting && pytest

# All modules
pytest modules/

# Frontend
cd packages/client-web && npm test
```

### Linting

```bash
# AES compliance
lint-arwaky-cli check modules/

# Python linting
ruff check modules/ && mypy modules/
```

---

## Important Paths

| Purpose       | Path                        |
| ------------- | --------------------------- |
| Source Code   | `modules/`                |
| Shared Types  | `modules/shared/src/`     |
| Scripting     | `modules/scripting/src/`  |
| Animator      | `modules/animator/src/`   |
| Compositor    | `modules/compositor/src/` |
| Rendering     | `modules/rendering/src/`  |
| System        | `modules/system/src/`     |
| CLI           | `modules/cli/src/`        |
| MCP           | `modules/mcp/src/`        |
| API           | `modules/api/src/`        |
| Frontend      | `packages/client-web/`    |
| Dev Dashboard | `packages/dev-web/`       |
| Legacy Code   | `archive/`                |
| Documentation | `docs/`                   |
| Scripts       | `scripts/`                |

---

## See Also

| Document                          | Role                                                                            |
| --------------------------------- | ------------------------------------------------------------------------------- |
| [PRD.md](PRD.md)                   | Strategic context — product vision, capability pipeline, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, AES101-AES506 enforcement                |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, workspace structure, dependency direction, concrete examples |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI — enforces the rules defined in RULES_AES.md                   |

---

*AGENT.md — Aligned with PRD {{ PRD_VERSION }} — Single source of truth for agent operations.*
*Architect: Raka Arwaky — Vision, Architecture, Authority.*
