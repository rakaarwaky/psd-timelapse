# Feature Backlog: CLI

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: Ready for QA
Last Updated: 2026-09-18

## Current Condition

- Done: FR-001..FR-007 shipped and green — `pytest modules/cli -q` → 89 passed, re-run on this branch tip at `898bb94` (2026-09-16); `22d5626` hardened the entry point so SIGINT/SIGTERM cancels an active render, joins the non-daemon worker, and releases its request id. WP-06 rebuilt the interactive studio at `6665e10`/`3ab5c72`/`5b05a7c` (live progress bar, styled banner, letter+number mnemonics, tab completion, XDG-cache debug output, taxonomy error codes on failure, and deferred Compositor/Renderer wiring so state-only commands never load native machinery). WP-04 pinned the success-payload key sets (FR-007) and the alias `-j` stderr notice at `45a1696`. `898bb94` restores config faults as exit `2` after the deferred wiring relocated the config load out of the container constructor.
- In Progress: None
- Blocked: None
- Next Action: Verification sweep against the recorded evidence (FRD § 6 AC-001..AC-004 and the 89-test suite). No open scope.
- Known scanner defect (root `WS-20`): `lint-arwaky-cli scan .` reports AES601 `protocol_count_mismatch` at `modules/cli/FRD.md:49` ("declares 7 requirements but 0 protocol classes"). The CLI is a surface-only feature — its command surface calls the scripting/system/compositor aggregates whose ABCs live in `modules/shared/src/`; the rule only counts classes inside `modules/<feature>/`, so the finding disappears when scanning `modules/` directly. Tracked upstream, no in-repo code fix.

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

| ID | Work Item | State | Rationale |
|---|---|---|---|
| CLI-DF-01 | `_cmd_debug` constructs all three feature containers before validating the subcommand (tech-lead P-1) | Deferred (fixed in T9) | Lazy `build_debug_command` in T9 removed the eager container construction. |
| CLI-DF-02 | `_build_mockup_assets`/`_build_cursor_assets` duplicate ~80% of their body (tech-lead SO-2) | Deferred (fixed in T3) | Folded into the `CompositorDebugAggregate` shared asset-preparation path. |
| CLI-DF-03 | Magic fallback `int(scripting_data.get('total_frames', 30))` (tech-lead Q-3) | Deferred (fixed in T3) | Replaced by the shared `DEFAULT_TOTAL_FRAMES` constant in the aggregate. |
| CLI-DF-04 | Output size `(1080, 1920)` hardcoded at 5 sites (tech-lead Q-4) | Deferred (fixed in T3) | Routed through the shared `DEFAULT_OUTPUT_SIZE` / `DEBUG_OUTPUT_SIZE` constants. |
| CLI-DF-05 | `inspect -g -j` silently drops geometry (tech-lead Q-6) | Deferred | Spec-accepted per FR-007; document in `--help` or route to debug-inspect payload when the help text next changes. |
| CLI-DF-06 | `zip(layers, classifications, strict=False)` masks a length mismatch (tech-lead Q-7) | Deferred | Switch to `strict=True` when the call site is next touched. |
| CLI-DF-07 | Help-block assertion covers `render`/`inspect`/`manifest`/`debug`/`job` but not `init`/`studio` (tech-lead M-1) | Deferred | Extend when the help text next changes. |
| CLI-DF-08 | `_REMEDIATION_HINTS` covers 4 of the CLI+System code space; `SystemErrorCode` failures render message-only (tech-lead M-2, UI/UX A2) | Deferred | Add hints for common `SystemErrorCode`s (e.g. `ENCODING_FAILED`) when the hints table next changes. |
| CLI-DF-09 | Two undocumented failure-adjacent shapes (`{"result": null}`, `{"cancelled": false}`) specified nowhere (tech-lead M-3, analyst BF-2) | Deferred (resolved by T10) | T10's `job result`/`job cancel` envelope shapes close this row. |
| CLI-DF-10 | Studio menu renders option 8 before 6 (tech-lead Q-5, UI/UX U3) | Deferred (fixed in T8) | T8 renumbered the studio menu. |
| CLI-DF-11 | `_current_psd` compat property (architect N-3, UI/UX C1) | Deferred | Remove when tests migrate off it. |
| CLI-DF-12 | `_menu` suffix not in AES102 strict allow-list (architect N-1) | Deferred (reconciled in T8/OD-7) | T8 added the allow-list entry. |
| CLI-DF-13 | FRD §7 says integration tests boot the installed entrypoint; `integration_cli.py` runs the repository entrypoint via subprocess with pinned `PYTHONPATH` (analyst TR-4) | Deferred | Wording overstates coverage; reword to "the repository entrypoint" when the FRD next changes. |
| CLI-DF-14 | SIGINT/SIGTERM handling hardened at `22d5626` but unspecified in FRD (analyst BF-4) | Deferred (documented in T1 §5) | T1's FRD amendment records the signal-handling row. |
| CLI-DF-15 | Extra positionals silently ignored by `render`/`inspect`/`manifest` while `init` rejects them (analyst BF-3) | Deferred (fixed in T6) | T6 raises `CliUsageError` on a second positional in all three commands. |
| CLI-DF-16 | `manifest -o` has two meanings: file path for `--stage scripting\|animator`, directory for `--stage all` (architect F-3) | Deferred | Document the split semantics in FRD §2 or normalize both stages. |
| CLI-DF-17 | WP-06 studio behaviors (live rich progress bar, collapsible banner, letter+number mnemonics, PSD-preferring tab completion, resolved output echo, taxonomy error codes, XDG-cache debug output) live only in BACKLOG change-log prose (analyst RC-5) | Deferred | Fold into FR-006 as business rules or mark as implementation notes. |
| CLI-DF-18 | Malformed run id exits 1 as `execution-failed` (devops R-3) | Deferred | Pinned by `unit_cli_error_envelope.py`; spec decision: reclassify as `usage-error`/exit 2 in a contract-change PR, or document the pinned behavior in FRD §5. |
| CLI-DF-19 | `_prompt` converts EOF/Ctrl+C into `StopIteration` (tech-lead E-3, devops R-1) | Deferred (fixed in T4) | T4 moved the `StopIteration` guard to cover `render_menu()` + `run_once()` together. |
| CLI-DF-20 | `SessionState.last_output_dir` written but never read (architect D-1, UI/UX U5) | Deferred (dropped in T7) | T7 removed the dead state; pre-fill as a suggested default if the output prompt next changes. |
| CLI-DF-21 | `DebugCommand` performs agent-level orchestration (architect S-2, tech-lead SO-1) | Deferred (moved behind T3 aggregate) | T3's `CompositorDebugAggregate` owns manifest staging and asset preparation. |
| CLI-DF-22 | Debug subcommands re-run Scripting + Animator end to end and re-parse both manifests per invocation (tech-lead P-1) | Deferred | Acceptable for diagnostics today; becomes a bottleneck if debug verbs enter a CI loop. T3's aggregate accepts a cached scene VO to avoid the re-run. |
| CLI-DF-23 | Bare `-> tuple` return annotations defeat mypy (tech-lead Q-2) | Deferred (fixed in T3) | T3 replaces the bare tuple with the typed `DebugAssetBundle` carrier. |
| CLI-DF-24 | `shutil.rmtree(out, ignore_errors=True)` in cache sweep silently swallows removal failures (tech-lead E-6) | Deferred | Acceptable for cache semantics; log a warning on sweep failure if the debug output dir next changes. |
| CLI-DF-25 | `_path_matches` runs a `glob` per completion keystroke (UI/UX P3) | Deferred | Fine at current scale. |
| CLI-DF-26 | Status conveyed partly by color (`[red]`, `[yellow]`, `[dim]`) (UI/UX A4) | Deferred | Keep the non-color prefix (`!`/`i`/`→`) as the primary signal; the color is a secondary cue. |
| CLI-DF-27 | Rich style strings scattered inline; no central style tokens (UI/UX V1) | Deferred | Centralize a small set of named styles when the studio TUI next changes. |
| CLI-DF-28 | Status glyph set ad hoc (`!`, `i`, `→`, `•`) (UI/UX V2) | Deferred | Define a fixed glyph legend and use uniformly when the studio TUI next changes. |
| CLI-DF-29 | Tab completion silently disappears where `readline` is absent (UI/UX A3) | Deferred | Print a one-time dim note when `_HAS_READLINE` is false. |
| CLI-DF-30 | Menu outcome strings not truncated/wrapped on narrow windows (UI/UX L2) | Deferred | Truncate or wrap to console width when the banner-width unification lands. |
| CLI-DF-31 | Classic inline progress line pads using `len(line)`; wide/multibyte characters break the `\r` padding math (UI/UX L3) | Deferred | Pad using display width or over-pad with a fixed max when the progress line next changes. |
| CLI-DF-32 | Render confirmation defaults to Yes (UI/UX U4) | Deferred | Flip to default-No for the expensive operation when the confirm prompt next changes. |
| CLI-DF-33 | Cancel words inconsistent: `q`/`quit`/`back` abort at PSD prompt but switch to automatic at output prompt (UI/UX U2) | Deferred | Make cancel words abort consistently when the output prompt next changes. |
| CLI-DF-34 | `job result` with no terminal evidence prints `{"result": null}` and exits 1 with no human explanation (UI/UX U6) | Deferred (resolved by T10) | T10's envelope shapes close this row. |
| CLI-DF-35 | `_DEBUG_SUBCOMMAND_RUNNERS` and the debug runners are tested only for happy-path output; the four negative-path cases (BF-1, TA-2) | Deferred (added in T6) | T6 adds the negative-path regression tests. |
| CLI-DF-36 | Scripting alias without file argument raises uncaught `IndexError` (tech-lead E-1) | Deferred (guarded in T6) | T6 guards the empty-argument case. |
| CLI-DF-37 | `scripting validate` forwards to `inspect` with no selection flags, which prints validate **and** classify prose (analyst LI-2) | Deferred | Either forward to a validate-only path or state in FRD §2 that aliases forward to the fuller `inspect` default. |
| CLI-DF-38 | Two failure channels for a failed render: raised exception → FR-004 envelope; terminal `FAILED` result → FR-007 result shape with `error` populated (analyst LI-3) | Deferred (boundary stated in T10 FR-004) | T10's FR-004 amendment states the boundary explicitly. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-10-11 | AES601 `protocol_count_mismatch` scanner defect recorded against this FRD line 49 (root `WS-20`); contracts live in `modules/shared/src/cli/` (CLI is surface-only, its aggregates sit in the other shared trees), verified with lint-arwaky 3.9.0 at `fae0447` | @raka |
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
| 2026-09-18 | T12: recorded CLI-DF-01 through CLI-DF-38 in the Deferred table; re-pinned test count to 101 (up from 89) at `1708a3f` after T3/T6/T8/T9/T10 landed | @raka |

## Scenario Evidence

{...}
