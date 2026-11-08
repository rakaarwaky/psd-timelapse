# Feature Backlog: Web UI upload

FRD: [FRD.md](FRD.md)

Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)

State: Idea (spec-only, no `src/`)

Last Updated: 2026-09-17

## Progress Overview

Done: none — this unit holds [DESIGN.md](DESIGN.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap.

Blocked: `API-04` (hosted profile) in modules/api is unbuilt.

Next Action: Nothing before P3 opens.

## Backlog Status

### DS-UPLOAD-001

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-UPLOAD-001 | DESIGN.md | Drag-drop zone and file picker | P3 | Spec | Drag-drop and file picker surface; no `src/` yet | Unassigned | API-04 | 2026-09-17 |

### DS-UPLOAD-002

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-UPLOAD-002 | DESIGN.md | Type and size pre-validation | P3 | Spec | Type/size checks before upload; no `src/` yet | Unassigned | API-04 | 2026-09-17 |

### DS-UPLOAD-003

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-UPLOAD-003 | DESIGN.md | Upload progress and failure states | P3 | Spec | Progress and failure states shown; no `src/` yet | Unassigned | API-04 | 2026-09-17 |

### DS-UPLOAD-004

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-UPLOAD-004 | DESIGN.md | API-confirmed job creation | P3 | Spec | No job created unless API confirms valid asset; no `src/` yet | Unassigned | API-04 | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|---|---|---|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
