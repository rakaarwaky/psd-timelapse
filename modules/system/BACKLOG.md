# Feature Backlog: System

FRD: [FRD.md](FRD.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-008 shipped and green — `pytest modules/system -q` → 74 passed on `feat/modules-consolidated-20260915` at `a282a44` (2026-09-15): 32 in `unit_system_configuration.py`, 2 in `unit_system_packaging_metadata.py` (workspace packaging metadata), the rest in the controller, orphan-cleanup, pipeline-config, progress, and workspace suites. The previous recorded count was 42 at `b8a624d`.
- In Progress: None
- Blocked: None
- Next Action: Map the 15 FRD Test Scenarios to named tests and re-run them as recorded evidence (SYSTEM-01).

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SYSTEM-FR-001 | FR-001 | Load typed local configuration | P0 | Done | `tests/unit_system_configuration.py` green with 32 tests at `a282a44`. Discovery is one ordered rule shared by CLI, API, and library callers: caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, `.psdtimelapse/config.json`, XDG config dir; a named file that is missing is an error. The optional integer `schema_version` is validated before the override keys, so a file this build cannot read reports the version instead of its keys as unknown. | @raka | None | 2026-09-15 |
| SYSTEM-FR-002 | FR-002 | Accept and reject render requests | P0 | Done | `tests/unit_system_controller.py` covers rejection, incl. `test_controller_rejects_second_active_run`, inside the 42-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| SYSTEM-FR-003 | FR-003 | Represent process state | P0 | Done | State transitions are exercised inside `unit_system_controller.py`'s 13 green tests; per-scenario evidence is owed to SYSTEM-01. | @raka | SYSTEM-01 | 2026-09-15 |
| SYSTEM-FR-004 | FR-004 | Aggregate progress | P0 | Done | Progress aggregation runs inside the 42-test suite; per-scenario evidence is owed to SYSTEM-01. | @raka | SYSTEM-01 | 2026-09-15 |
| SYSTEM-FR-005 | FR-005 | Structured logging and error context | P0 | Done | Exercised by the module suite (42 green); the logging VO itself has `modules/shared`'s `unit_taxonomy_logging.py`; per-scenario evidence is owed to SYSTEM-01. | @raka | SYSTEM-01 | 2026-09-15 |
| SYSTEM-FR-006 | FR-006 | Handle cancellation and cleanup | P0 | Done | `test_controller_cancellation_cleans_partial_output` (`unit_system_controller.py`) plus `unit_orphan_cleanup.py` (9 tests) and `smoke_orphan_cleanup.py`, all green. | @raka | None | 2026-09-15 |
| SYSTEM-FR-007 | FR-007 | Manage local output and run evidence | P0 | Done | `unit_orphan_cleanup.py` (9 tests) and `smoke_orphan_cleanup.py` green inside the 42-test run. | @raka | None | 2026-09-15 |
| SYSTEM-FR-008 | FR-008 | Support retry after terminal state | P0 | Done | `test_controller_retry_uses_fresh_run_identity` (`unit_system_controller.py`) green. | @raka | None | 2026-09-15 |
| P0-CTRL | FR-002 | Sequential one-job controller (conflict / cancel / retry) | P0 | Done | `unit_system_controller.py` is green with 13 tests at `b8a624d`; its name predates the per-FR split and is kept as the controller's tracking id. | @raka | None | 2026-09-15 |
| SYSTEM-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Ready | The controller and configuration suites plainly cover several of the 15 declared scenarios, but nobody has mapped scenario-to-test and re-run it as evidence; until then the FRD scenarios are unverified, not passing. | Unassigned | None | 2026-09-15 |
| SYSTEM-02 | FR-006 | `CLEANUP_FAILED` is declared and never raised | P0 | Ready | `modules/shared/src/system/taxonomy_system_error.py:51` defines it and no other file in `modules/` references it, so no cleanup-failure path emits it; the call is to raise it when cleanup fails after a terminal result or delete it from the enum and the FRD error table. | Unassigned | None | 2026-09-15 |

## Blockers

None.

## Dependencies

`SYSTEM-02`'s enum lives in `modules/shared` (`taxonomy_system_error.py`) — closing it edits shared's taxonomy and this FRD's error table together.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 42 functional tests green at `b8a624d`; this module has no `benches/` directory. |
| Type gate | Ready | System is not in the CI mypy scope (root `WS-03`); `mypy-system.ini` exists but no gate reads it (root `WS-04`). |
| Scenario evidence | Ready | FRD declares 15 Test Scenarios, none self-checked at authoring; the mapping gap is `SYSTEM-01`. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | 42 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done rows | @raka |
| 2026-09-15 | FR-001: `$PSD_TIMELAPSE_CONFIG` joins discovery and `schema_version` is validated (`a282a44`); packaging metadata guard added (`b90c40b`) | @raka |
