# BACKLOG — System

Real condition of `modules/system`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — sequential controller, configuration, progress, cancellation, cleanup.

Last verified: `develop @ dba2b35`, 2026-09-15 — `pytest modules/system -q` →
**42 passed in 0.46s**.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| P0-CTRL — sequential one-job controller (conflict / cancel / retry) | ✅ Done | `tests/unit_system_controller.py` green (13 tests), incl. `test_controller_rejects_second_active_run`, `test_controller_cancellation_cleans_partial_output`, `test_controller_retry_uses_fresh_run_identity` |
| Certified default configuration, locked output spec rejection | ✅ Done | `tests/unit_system_configuration.py` green (15 tests), incl. `test_certified_defaults_apply_without_any_config_file`, `test_locked_output_spec_fields_are_rejected` |
| Orphan run-directory cleanup | ✅ Done | `tests/unit_orphan_cleanup.py` green (9 tests), `tests/smoke_orphan_cleanup.py` |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| SYSTEM-01 | None of the 15 FRD scenarios carries individually recorded evidence | ⬜ Open | The controller and configuration suites plainly cover several of them, but nobody has mapped scenario-to-test and re-run it as evidence. Until then the FRD scenarios are unverified, not passing |
| SYSTEM-02 | `CLEANUP_FAILED` is declared and never raised | ⬜ Open | `modules/shared/src/system/taxonomy_system_error.py:51` defines it; no other file in `modules/` references it, so no cleanup failure path emits it. Decide: raise it when cleanup fails after a terminal result, or delete it from the enum and the FRD error table |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 15 scenarios, none self-checked at authoring time.
Module suite is green (42 tests); see SYSTEM-01 for the mapping gap.
