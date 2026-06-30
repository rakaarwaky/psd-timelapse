---
trigger: always
description: "Single source of truth for PSD Timelapse. AES architecture, core mechanics, conventions, and agent instructions. Aligned with PRD v2.0.0."
---

# PSD Timelapse -- Agentic Engineering System (AES)

{% set PRD_VERSION = "2.0.0" %}
{% set SOURCE_OF_TRUTH = "PRD.md" %}
{% set ARCHITECTURE_MODEL = "Agent-Centric / Domain-Driven" %}
{% set RULES_SOURCE = "RULES_AES.md" %}

## CRITICAL INSTRUCTION

{% if action_required %}
  READ {{ SOURCE_OF_TRUTH }} ({{ relevant_section }})
  THEN execute within constraints defined below.
{% endif %}

Every action MUST reference this document. When ambiguity exists, PRD.md is the authority.
This document is the operational contract — PRD.md is the strategic contract.

---

## Project Identity

```
INPUT  = *.psd (Adobe Photoshop layer tree)
OUTPUT = *.mp4 (H.264, 1920x1080, 30fps, CRF 18)
PURPOSE = Transform static PSD into cinematic process video.
```

Core Insight:
  Every PSD already contains the complete history in its layer structure.
  We do not record the process -- we reconstruct it.

---

## Execution

### Entry Points

```bash
# CLI
python -m modules.cli

# API
uvicorn modules.api.src.main:app --reload

# MCP
python -m modules.mcp.src.mcp_server
```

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

| Purpose | Path |
|---------|------|
| Source Code | `modules/` |
| Shared Types | `modules/shared/src/` |
| Scripting | `modules/scripting/src/` |
| Animator | `modules/animator/src/` |
| Compositor | `modules/compositor/src/` |
| Rendering | `modules/rendering/src/` |
| System | `modules/system/src/` |
| CLI | `modules/cli/src/` |
| MCP | `modules/mcp/src/` |
| API | `modules/api/src/` |
| Frontend | `packages/client-web/` |
| Dev Dashboard | `packages/dev-web/` |
| Legacy Code | `archive/` |
| Documentation | `docs/` |
| Scripts | `scripts/` |

---

## Authority Stack

These four documents form the project's single source of truth. Read them in priority order when context is needed.

| Priority | Document | Role |
|----------|----------|------|
| 1 | [PRD.md](PRD.md) | Strategic contract — product vision, architecture, technology stack, feature matrix, design principles |
| 2 | [RULES_AES.md](RULES_AES.md) | Enforcement rules — 24 AES rules across 5 groups (Naming, Import, Quality, Role, Orphan) |
| 3 | [AGENTS.md](AGENTS.md) | Operational contract — execution commands, paths, conventions (this file) |
| 4 | [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture specification — 7-layer hierarchy, DI wiring, naming philosophy, concrete examples |

**When to reference each:**
- Design decisions, technology choices, feature scope → PRD.md
- Naming rules, file patterns, role violations → RULES_AES.md
- Import boundaries, layer hierarchy, dependency direction, concrete examples → ARCHITECTURE.md
- Running tests, linting, starting services, file paths → AGENTS.md (this file)

---

*AGENT.md — Aligned with PRD {{ PRD_VERSION }} — Single source of truth for agent operations.*
*Architect: Raka Arwaky — Vision, Architecture, Authority.*
