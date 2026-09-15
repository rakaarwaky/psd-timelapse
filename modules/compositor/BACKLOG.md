# Feature Backlog: Compositor

FRD: [FRD.md](FRD.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-005 shipped and green — `pytest modules/compositor -q` → 180 passed across 15 files at `b8a624d` (2026-09-15), with orchestration and frame streaming covered by `unit_compositor_orchestrator.py`, `unit_compositor_frame_stream.py` and `unit_compositor_hardening.py`; 12 benchmark tests across 6 files run outside the gate since `7950553`.
- In Progress: None
- Blocked: None
- Next Action: Map the 10 FRD Test Scenarios to named tests and re-run them as recorded evidence (COMP-01).

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| COMP-FR-001 | FR-001 | Interaction UI capability | P0 | Done | `regression_compositor_interaction_overlay_coords.py` and `regression_compositor_interaction_overlay_tracking.py` green inside the 180-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| COMP-FR-002 | FR-002 | Photoshop UI capability | P0 | Done | `unit_compositor_photoshop_ui_safe_area.py` and `regression_compositor_ui_screen_fixed.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| COMP-FR-003 | FR-003 | Design mockup capability | P0 | Done | `unit_compositor_design_mockup.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| COMP-FR-004 | FR-004 | Canvas mapping capability | P0 | Done | `unit_compositor_canvas_mapping.py` and `regression_compositor_ui_canvas_scaling.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| COMP-FR-005 | FR-005 | Camera projection capability | P0 | Done | `unit_compositor_camera_projection.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| P0-CURSOR | FR-001 | Cursor/brush tracking on the interaction overlay | P0 | Done | Merged into `develop` as PRs #44–#47 with CI green; tracking regression named in the `COMP-FR-001` row. | @raka | None | 2026-09-15 |
| P0-48 | FR-001 | Drag cursor rides the projected design center | P0 | Done | Was an open conflicting PR whose gates failed 41x on `develop`; reconciled and merged as `cd0e397` (PR #48, 2026-09-14) after 433/433 green on the merge branch. | @raka | None | 2026-09-14 |
| COMP-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Ready | Several of the 10 declared scenarios are plainly covered by named regression tests (overlay tracking, UI canvas scaling, frame stream ordering) but nobody has mapped scenario-to-test and re-run it as evidence; the visual claims the scenarios name — "wipe rather than a flicker", "without jitter" — carry no assertion at all and may stay unverifiable by test. | Unassigned | None | 2026-09-15 |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 180 functional tests green at `b8a624d`; benches (12 tests, 6 files) out of the gate since root `WS-07` (`7950553`). |
| Type gate | Ready | Compositor is not in the CI mypy scope (root `WS-03`); `mypy-compositor.ini` exists but no gate reads it (root `WS-04`). |
| Scenario evidence | Ready | FRD declares 10 Test Scenarios, none self-checked at authoring; the mapping gap is `COMP-01`. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-14 | P0-48 merged as `cd0e397` (PR #48) after 433/433 on the merge branch | @raka |
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 180 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
