# Feature Backlog: System

FRD: [FRD.md](FRD.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-008 shipped and green — `pytest modules/system -q` → 42 passed at `b8a624d` (2026-09-15): 13 in `unit_system_controller.py`, 15 in `unit_system_configuration.py`, 9 in `unit_orphan_cleanup.py`, the rest in `smoke_orphan_cleanup.py`.
- In Progress: None
- Blocked: None
- Next Action: Map the 15 FRD Test Scenarios to named tests and re-run them as recorded evidence (SYSTEM-01).

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SYSTEM-FR-001 | FR-001 | Load typed local configuration | P0 | Done | `tests/unit_system_configuration.py` green (15 tests), incl. `test_certified_defaults_apply_without_any_config_file` and `test_locked_output_spec_fields_are_rejected`. | @raka | None | 2026-09-15 |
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
