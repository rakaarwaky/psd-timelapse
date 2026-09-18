# Feature Backlog: CLI

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: Ready for QA
Last Updated: 2026-09-16

## Current Condition

- Done: FR-001..FR-007 shipped and green — `pytest modules/cli -q` → 89 passed, re-run on this branch tip at `898bb94` (2026-09-16); `22d5626` hardened the entry point so SIGINT/SIGTERM cancels an active render, joins the non-daemon worker, and releases its request id. WP-06 rebuilt the interactive studio at `6665e10`/`3ab5c72`/`5b05a7c` (live progress bar, styled banner, letter+number mnemonics, tab completion, XDG-cache debug output, taxonomy error codes on failure, and deferred Compositor/Renderer wiring so state-only commands never load native machinery). WP-04 pinned the success-payload key sets (FR-007) and the alias `-j` stderr notice at `45a1696`. `898bb94` restores config faults as exit `2` after the deferred wiring relocated the config load out of the container constructor.
- In Progress: None
- Blocked: None
- Next Action: Verification sweep against the recorded evidence (FRD § 6 AC-001..AC-004 and the 89-test suite). No open scope.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLI-FR-001 | FR-001 | Parse and validate arguments | P0 | Done | `unit_cli_entrypoint.py` and `integration_cli.py` green inside the 89-test run at `898bb94`. | @raka | None | 2026-09-16 |
| CLI-FR-002 | FR-002 | Delegate business operations | P0 | Done | `unit_cli_surfaces.py` covers the `inspect`, `manifest`, `debug`, `job` and `studio` delegation and `unit_cli_interactive_menu.py` the menu, inside the 89-test run. | @raka | None | 2026-09-16 |
| CLI-FR-003 | FR-003 | Format diagnostic output | P0 | Done | Prose output is asserted by the suite, incl. `test_alias_verbs_do_not_honour_the_json_flag_on_success`, which pins the CLI-02 deviation as current behavior. | @raka | None | 2026-09-15 |
| P1-02 | FR-004 | Machine-readable error envelope for `-j`/`job` failures | P1 | Done | `tests/unit_cli_error_envelope.py` green at `b8a624d`; the exit-code contract (`0` help, `2` usage, `1` execution failure) is pinned by FRD § 5; `898bb94` keeps a locked-field config fault on the `2` side after WP-06 6.9 deferred the config load out of `SystemContainer.__init__`. The old plan's `docs/cli-automation.md` deliverable was deleted and the FRD is the authority. | @raka | None | 2026-09-16 |
| CLI-FR-005 | FR-005 | Initialize the local workspace | P0 | Done | `init [target-dir]` links `.psdtimelapse`/`.venv` to the XDG dirs and lists them in the target `.gitignore`; covered by `unit_cli_entrypoint.py` inside the 89-test run at `898bb94`. | @raka | None | 2026-09-16 |
| CLI-FR-006 | FR-006 | Launch the interactive studio | P0 | Done | `studio` (and a bare entrypoint) opens the menu loop over the same typed surfaces. Rebuilt in WP-06 at `6665e10`/`3ab5c72`/`5b05a7c`: live rich progress bar, collapsible banner, letter+number mnemonics, PSD-preferring tab completion, resolved output echo, taxonomy error codes via the failure envelope, and XDG-cache debug output. Covered by `unit_cli_interactive_menu.py`. | @raka | None | 2026-09-16 |
| CLI-FR-007 | FR-007 | Publish the success payload shape | P0 | Done | FRD FR-007 pins the fixed top-level key set for every JSON-emitting success command (`inspect`, `debug inspect`, `job status`/`system status`, `job config`, `render`/`job result`) with no `"ok"` key, distinct from the FR-004 failure envelope. `unit_cli_error_envelope.py` pins each set and fails if a command adds, drops, or renames a top-level key (`test_success_json_key_sets_are_unchanged`, `test_inspect_nested_payload_keys_are_unchanged`, `test_render_success_payload_has_the_pinned_key_set`), added at `45a1696`. | @raka | None | 2026-09-16 |
| CLI-01 | FR-007 | Success payload shape is unspecified | P0 | Done | Closed by FR-007 and `45a1696`: the render/inspect/debug/job success key sets are pinned in the FRD table and asserted by `unit_cli_error_envelope.py`, so consumers can now predict stdout on success. | @raka | None | 2026-09-16 |
| CLI-02 | FR-003 | Legacy aliases (`scripting`, `animator`) ignore `-j` on the success path | P1 | Done | Resolved as a documented deviation at `45a1696`: FR-003 keeps prose on the alias success path and failure paths honour JSON; passing `-j` to an alias now prints a one-line stderr notice (`test_alias_verb_warns_on_stderr_when_json_requested`) so the ignored flag is not silent. PRD P1.2 amended 2026-09-18 to name the JSON-honouring diagnostics (`inspect -l -j`, `inspect -c -j`, `system progress`) and move `scripting parse`, `scripting classify`, and `animator` into the deviation sentence with this row as the reference; the deviation is no longer a PRD conflict. | @raka | None | 2026-09-18 |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 89 functional tests green, re-run at `898bb94`, up from 79 at `22d5626`. |
| Type gate | Done | `mypy --config-file mypy-cli.ini modules/cli/src modules/root_cli_main_entry.py` now runs in the `ci.yml` Lint job as of root `WS-03`/`WS-04` closure at `c418256`. That config's `follow_imports` went `skip`→`silent`, which resolves the `ErrorCode` union alias and clears 3 pre-existing `#53` errors; its `disallow_untyped_defs` strictness is kept. |
| Scenario evidence | Deferred | The FRD declares no Test Scenarios section by design; verification is the 89-test suite plus FRD § 6 AC-001..AC-004. |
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
| 2026-09-15 | CLI entry hardening from WP-02 landed at `22d5626` (`root_cli_main_entry.py`): signal-driven cancel with a bounded join, explicit exception handling in every shutdown path, request-id bind and release. 79 tests re-run green; `CLI-01` stayed open because the success payload was still unspecified | @raka |
| 2026-09-16 | WP-06 interactive studio rebuild (`6665e10`/`3ab5c72`/`5b05a7c`): live progress, collapsible banner, letter+number mnemonics, tab completion, resolved-output echo, taxonomy error codes, XDG-cache debug output, deferred Compositor/Renderer wiring. New CLI-FR-005/006 rows | @raka |
| 2026-09-16 | WP-04 success-payload pins and alias `-j` notice (`45a1696`) close CLI-01 (FR-007 key sets pinned) and CLI-02 (deviation surfaced on stderr); added CLI-FR-007 row | @raka |
| 2026-09-16 | `898bb94` restores locked-field config faults to exit `2` after 6.9 deferred the config load; 89 tests re-run green; module State → Done / Ready for QA | @raka |
| 2026-09-17 | CLI-02 PRD conflict resolved: P1.2 amended to remove `animator` from JSON-diagnostics list | @raka |
| 2026-09-18 | P1.2 amended (T1+T2): JSON diagnostics named as `inspect -l -j`, `inspect -c -j`, `system progress`; `scripting parse`/`classify`/`animator` moved into the deviation sentence with the CLI-02 reference. CLI FRD render row drops the `--fps`/`--crf` phantom flags, adds `--config`, and pins the certified locked output spec | @raka |
