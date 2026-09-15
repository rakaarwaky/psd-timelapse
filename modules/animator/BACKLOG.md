# Feature Backlog: Animator

FRD: [FRD.md](FRD.md)
State: Done
Health: Ready for QA
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-003 shipped and green — `pytest modules/animator -q` → 28 passed at `b8a624d` (2026-09-15); 7 benchmark tests across 3 files in `benches/` run outside the pass/fail gate since `7950553`.
- In Progress: None
- Blocked: None
- Next Action: No open Animator item; the only real gap is animator's absence from the CI mypy scope, which closes under root `WS-03`.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| ANIM-FR-001 | FR-001 | Drag path animator | P0 | Done | `tests/acceptance_fr001_drag_path.py` and `unit_animator_paths.py` green inside the 28-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| ANIM-FR-002 | FR-002 | Brush path animator | P0 | Done | `tests/acceptance_fr002_brush_path.py` green inside the 28-test run. | @raka | None | 2026-09-15 |
| ANIM-FR-003 | FR-003 | Manifest writer | P0 | Done | `tests/acceptance_fr003_write_manifest.py` green inside the 28-test run, alongside `contract_animator.py`, `e2e_animator.py`, `integration_animator.py` and `smoke_animator.py`. | @raka | None | 2026-09-15 |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 28 functional tests green at `b8a624d`; benches (7 tests, 3 files) out of the gate since root `WS-07` (`7950553`). |
| Type gate | Ready | Animator is not in the CI mypy scope — a workspace-level gap tracked as root `WS-03`, not an animator defect. |
| Scenario evidence | Ready | FRD declares 3 Test Scenarios; all 3 were self-checked by the author at write time, none re-audited scenario-to-test. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 28 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
