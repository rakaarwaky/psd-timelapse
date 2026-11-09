# BACKLOG — Animator

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-09-18

## Progress Overview

Done: FR-ANIMATOR-001..FR-ANIMATOR-003 shipped and green — `pytest modules/animator -q` → 38 passed at `ddeba77` (2026-09-18). All 3 FRD Test Scenarios carry named tests and re-run green at `ddeba77`.

## Backlog Status

### FR-ANIMATOR-001: Drag path animator

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr001_drag_path.py` and `tests/unit_animator_paths.py` green inside the 38-test run at `ddeba77`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-ANIMATOR-002: Brush path animator

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr002_brush_path.py` green inside the 38-test run; the reveal-window arithmetic behind it, `compute_reveal_frame_range`, gained `tests/unit_animator_timeline.py` (8 tests) when the clip-mask clamp landed (`9f4385a`), and the clamp flag now returns as a 3-tuple (`ba79c80`). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-ANIMATOR-003: Manifest writer

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr003_write_manifest.py` green inside the 38-test run, alongside `contract_animator.py`, `e2e_animator.py`, `integration_animator.py`, `smoke_animator.py` and `unit_animator_progress.py`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
