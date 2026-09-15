# Feature Backlog: CLI

FRD: [FRD.md](FRD.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-004 shipped and green — `pytest modules/cli -q` → 79 passed across 6 files, re-run at `22d5626` (2026-09-15); the same commit hardened the CLI entry point (`modules/root_cli_main_entry.py`) so SIGINT/SIGTERM cancels an active render, joins the non-daemon worker, and releases its request id.
- In Progress: None
- Blocked: None
- Next Action: Decide the per-command success payload shape so CLI-01 becomes testable.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLI-FR-001 | FR-001 | Parse and validate arguments | P0 | Done | `unit_cli_entrypoint.py` and `integration_cli.py` green inside the 79-test run at `22d5626`. | @raka | None | 2026-09-15 |
| CLI-FR-002 | FR-002 | Delegate business operations | P0 | Done | `unit_cli_surfaces.py` covers the `inspect`, `manifest`, `debug`, `job` and `studio` delegation and `unit_cli_interactive_menu.py` the menu, inside the 79-test run. | @raka | None | 2026-09-15 |
| CLI-FR-003 | FR-003 | Format diagnostic output | P0 | Done | Prose output is asserted by the suite, incl. `test_alias_verbs_do_not_honour_the_json_flag_on_success`, which pins the CLI-02 deviation as current behavior. | @raka | None | 2026-09-15 |
| P1-02 | FR-004 | Machine-readable error envelope for `-j`/`job` failures | P1 | Done | `tests/unit_cli_error_envelope.py` green at `b8a624d`; the exit-code contract (`0` help, `2` usage, `1` execution failure) is pinned by FRD § 5; the old plan's `docs/cli-automation.md` deliverable was deleted and the FRD is the authority. | @raka | None | 2026-09-15 |
| CLI-01 | — | Success payload shape is unspecified | P0 | Refinement | Still a spec gap, and `22d5626` did not touch it: that commit hardened the entry point's shutdown and correlation behaviour (cancel on SIGINT/SIGTERM, bounded join, request id bound and released per invocation), which is orthogonal to what a successful command prints. Consumers can predict stdout on failure and still cannot predict it on success, so the row stays untestable until the spec decides. | @raka | None | 2026-09-15 |
| CLI-02 | FR-003 | Legacy aliases (`scripting`, `animator`) ignore `-j` on the success path | P1 | Refinement | Documented deviation: stdout stays prose while the flag was supplied; FRD FR-003 already makes prose the rule for Scripting/Animator diagnostics, so closing this is a spec change, not a bug fix — failure paths do honour JSON mode (mode is read from raw argv). | @raka | None | 2026-09-15 |

## Blockers

CLI-01 — the FRD specifies no success-payload section — @raka must fix the spec before the behavior can be tested.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 79 functional tests across 6 files green at `22d5626`. |
| Type gate | Ready | CLI is not in the CI mypy scope (root `WS-03`); `mypy-cli.ini` exists but no gate reads it (root `WS-04`). |
| Scenario evidence | Deferred | The FRD declares no Test Scenarios section by design; verification is the 79-test suite plus FRD § 6 AC-001..AC-004. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | 79 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | CLI-02 reclassified Deferred → Refinement: documented deviation awaiting a spec decision, not deferred scope | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split, CLI-01 re-stated as a spec gap | @raka |
| 2026-09-15 | CLI entry hardening from WP-02 landed at `22d5626` (`root_cli_main_entry.py`): signal-driven cancel with a bounded join, explicit exception handling in every shutdown path, request-id bind and release. 79 tests re-run green; `CLI-01` stays open because the success payload is still unspecified | @raka |
