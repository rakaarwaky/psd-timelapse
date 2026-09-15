# Feature Backlog: Scripting

FRD: [FRD.md](FRD.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-004 shipped and green — `pytest modules/scripting -q` → 81 passed at `b8a624d` (2026-09-15); 14 benchmark tests across 4 files in `benches/` run outside the pass/fail gate since `7950553`.
- In Progress: None
- Blocked: None
- Next Action: Commit a malformed-PSD fixture so the FR-001 invalid-input edge cases run against a real file (SCRIPT-01).

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SCRIPT-FR-001 | FR-001 | Read and validate one PSD | P0 | Done | `tests/acceptance_fr001_validate_psd.py`, `unit_scripting_psdtools_adapter.py` and `unit_scripting_psdtools_negative_paths.py` green inside the 81-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| SCRIPT-FR-002 | FR-002 | Extract and classify layers | P0 | Done | `tests/acceptance_fr002_classify_layers.py`, `unit_scripting_layer_classifier.py` and `unit_scripting_visibility_mapping.py` green inside the 81-test run. | @raka | None | 2026-09-15 |
| SCRIPT-FR-003 | FR-003 | Calculate sequential timing | P0 | Done | `tests/acceptance_fr003_sequential_timing.py` and `unit_scripting_timeline_calculator.py` green inside the 81-test run. | @raka | None | 2026-09-15 |
| SCRIPT-FR-004 | FR-004 | Write a manifest | P0 | Done | `tests/acceptance_fr004_write_manifest.py`, `unit_scripting_manifest_writer.py` and `unit_scripting_manifest_motion.py` green inside the 81-test run. | @raka | None | 2026-09-15 |
| SCRIPT-01 | FR-001 | No corrupt or zero-layer PSD fixture for the invalid-input scenarios | P0 | Ready | `fixtures/` holds `sycan-pants.psd`, `sycan-front-shirt.psd`, `fixture-manifest.json` and `README.md` but no malformed PSD, so FR-001's edge cases are asserted through in-test fakes; a committed fixture is needed to make the check reproducible in CI. | Unassigned | None | 2026-09-15 |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 81 functional tests green at `b8a624d`; benches (14 tests, 4 files) out of the gate since root `WS-07` (`7950553`). |
| Type gate | Done | CI mypy covers `modules/scripting/src` — one of only two scoped src trees (root `WS-03`). |
| Scenario evidence | Ready | FRD declares 8 Test Scenarios; all 8 were self-checked by the author at write time, none re-audited scenario-to-test. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 81 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
