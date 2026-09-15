# BACKLOG — CLI

FRD: [FRD](FRD.md)
Tier: P0
State: ⬜ Open
Next action: Decide the per-command success payload shape so CLI-01 becomes testable.
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/cli -q` → 79 passed

Real condition of `modules/cli`. Nothing here is a requirement, and nothing in
the FRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P0 — developer utility surface over the Scripting, Animator, and System aggregates.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | `inspect`, `manifest`, `debug`, `job`, `studio` surfaces + interactive menu | P0 | ✅ Done | 79 tests pass across 6 files: `unit_cli_entrypoint.py`, `unit_cli_surfaces.py`, `unit_cli_debug_command.py`, `unit_cli_interactive_menu.py`, `unit_cli_error_envelope.py`, `integration_cli.py` | — |
| P1-02 | FR-004 | machine-readable error envelope for `-j`/`job` failures | P1 | ✅ Done | `tests/unit_cli_error_envelope.py` green at `62d1bf0`; envelope spec is [FRD § FR-004](FRD.md). The old plan named a `docs/cli-automation.md` deliverable; that file was deleted and the FRD is the authority | — |
| — | — | Exit-code contract (`0` help, `2` usage, `1` execution failure) | P0 | ✅ Done | FRD §5 and `unit_cli_error_envelope.py` | — |
| CLI-01 | — | FRD specifies commands, flags, exit codes, and the failure envelope, but not the per-command **success** payload shape | P0 | ⬜ Open | Consumers can predict stdout on failure and cannot predict it on success. Needs a spec decision before it can be tested | — |
| CLI-02 | FR-003 | Legacy aliases (`scripting`, `animator`) ignore `-j` on the success path, so stdout stays prose while the flag was supplied | P1 | ❄️ Deferred | Documented deviation, asserted as current behavior by `test_alias_verbs_do_not_honour_the_json_flag_on_success`. FRD FR-003 already makes prose the rule for Scripting/Animator diagnostics, so closing this is a spec change, not a bug fix. Failure paths do honour JSON mode (mode is read from raw argv) | — |

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section; verification is the 79-test suite above.
