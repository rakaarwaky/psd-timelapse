# BACKLOG — Shared Contracts and Taxonomy

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-09-18

## Progress Overview

FR-001..FR-004 shipped and green — `pytest modules/shared -q` → 28 passed at `b8a624d` (2026-09-15), after SHARED-01 restored the module's own test collection. In Progress: None. Blocked: None. No open Shared item; scenario evidence for shared contracts accrues in the consuming modules' audits (`COMP-01`, `RENDER-01`, `SYSTEM-01`). Deferred: `SHARED-ANIM-01` (camera_keyframes field tracker) and `SHARED-COMP-01` (RasterizerProtocol added to shared renderer contracts).

## Backlog Status

### FR-SHARED-001: Define stable contracts

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Imported by every other module and conformance-checked in consumer suites (`contract_scripting.py`, `contract_animator.py`, `contract_compositor_import_surface.py`, `contract_renderer_import_surface.py`); FRD § 4 AC-001. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-SHARED-002: Define typed domain values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/unit_taxonomy_errors.py`, `unit_taxonomy_logging.py`, `unit_taxonomy_scripting_constant.py` and `unit_taxonomy_xdg_paths.py` are the 28 green tests at `b8a624d`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-SHARED-003: Preserve manifest compatibility

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | The manifest VOs are exercised loss-free through scripting's writer acceptance tests (`acceptance_fr004_write_manifest.py`); FRD § 4 AC-002. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-SHARED-004: Define controller state values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Consumed by `modules/system`'s controller suite (42 green tests there); FRD § 4 AC-003. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| DATA.md | Data requirements and domain values | [DATA.md](DATA.md) |
