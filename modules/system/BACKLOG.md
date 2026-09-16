# Feature Backlog: System

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-16

## Current Condition

- Done: FR-001..FR-008 shipped and green — `pytest modules/system -q` → 95 passed on `feat/modules-consolidated-20260915` at `22d5626` (2026-09-15): 32 in `unit_system_configuration.py`, 13 in `unit_system_controller.py`, 9 in `unit_orphan_cleanup.py`, 9 in `unit_system_pipeline_config.py`, 6 in `unit_system_progress_terminal_state.py`, 5 in `unit_system_workspace_config_dirs.py`, 2 in `unit_system_packaging_metadata.py`, and 19 in `unit_system_run_lifecycle.py`, which carries the WP-02 lifecycle evidence: spawn rollback, per-stage timeout budgets, cancellation flush, progress reset, best-effort evidence, and `CLEANUP_FAILED`. `smoke_orphan_cleanup.py` contributed nothing at that hash — it ran at import time and collected zero tests, which `SYSTEM-04` closed later at `83e781e`. The previous recorded count was 76 at `fa19c37`. A failed or cancelled run now freezes `overall_percent` at the last active stage instead of reporting 100, and `prepare()` honours a configured `output_dir`/`workspace_dir` (both `9f4385a`). That per-file breakdown predates `SYSTEM-03`/`SYSTEM-04`/`SYSTEM-05`: `pytest modules/system -q` → 108 passed at `d06c1aa` (2026-09-16).
- In Progress: None
- Blocked: None
- Next Action: Close the live half of `SYSTEM-05`. The release path is unit-proven and the
  brick was observed live, but no benign injection has yet failed a render mid-encode on a
  live `psd-api`, so the fix has not been watched curing the process it was written for.
  Dashboard `P2-02` steps 5-7 depend on the same re-run.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SYSTEM-FR-001 | FR-001 | Load typed local configuration | P0 | Done | `tests/unit_system_configuration.py` green with 32 tests at `a282a44`. Discovery is one ordered rule shared by CLI, API, and library callers: caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, `.psdtimelapse/config.json`, XDG config dir; a named file that is missing is an error. The optional integer `schema_version` is validated before the override keys, so a file this build cannot read reports the version instead of its keys as unknown. | @raka | None | 2026-09-15 |
| SYSTEM-FR-002 | FR-002 | Accept and reject render requests | P0 | Done | `tests/unit_system_controller.py::test_controller_rejects_second_active_run` plus `tests/unit_system_workspace_config_dirs.py::test_missing_input_is_rejected_before_any_run_folder` and `test_unsupported_input_extension_is_rejected`, green at `fa19c37`. | @raka | None | 2026-09-15 |
| SYSTEM-FR-003 | FR-003 | Represent process state | P0 | Done | State transitions exercised by the 13 tests in `unit_system_controller.py`; scenario-by-scenario evidence recorded in [Scenario evidence](#scenario-evidence). Every emitted stage but `ANIMATING` is observed by a test. | @raka | None | 2026-09-15 |
| SYSTEM-FR-004 | FR-004 | Aggregate progress | P0 | Done | `test_progress_is_monotonic` (`unit_system_controller.py`) plus the 6 tests in `unit_system_progress_terminal_state.py`, which pin that a `FAILED` or `CANCELLED` run freezes at the last active stage's percentage instead of reporting 100 (`9f4385a`). | @raka | None | 2026-09-15 |
| SYSTEM-FR-005 | FR-005 | Structured logging and error context | P0 | Done | The controller suite asserts the evidence log holds the error on a cancelled run (`test_controller_cancellation_cleans_partial_output`); `unit_system_run_lifecycle.py::test_unwritable_evidence_is_dropped_not_raised` and `::test_cancellation_flushes_evidence_and_tags_the_cancel_code` pin the best-effort rule FR-005 states: a failing write degrades and never fails the render, and terminal evidence still reaches disk. Each record carries the request id from the shared contextvar when one was bound. The logging VO has `modules/shared`'s `unit_taxonomy_logging.py`; scenario rows recorded in [Scenario evidence](#scenario-evidence). | @raka | None | 2026-09-15 |
| SYSTEM-FR-006 | FR-006 | Handle cancellation and cleanup | P0 | Done | `test_controller_cancellation_cleans_partial_output` (`unit_system_controller.py`) plus `unit_orphan_cleanup.py` (9 tests), green at `22d5626`. A cleanup failure after a terminal result no longer disappears: `_cleanup` logs it and records it in the run's evidence under `CLEANUP_FAILED` for the stage that was running. `smoke_orphan_cleanup.py` collects no tests and proves nothing. | @raka | None | 2026-09-15 |
| SYSTEM-FR-007 | FR-007 | Manage local output and run evidence | P0 | Done | `unit_orphan_cleanup.py` (9 tests) and `unit_system_workspace_config_dirs.py` (5 tests: the per-PSD XDG layout, configured `output_dir`/`workspace_dir`, and an explicit request path still winning) green at `fa19c37`. | @raka | None | 2026-09-15 |
| SYSTEM-FR-008 | FR-008 | Support retry after terminal state | P0 | Done | `test_controller_retry_uses_fresh_run_identity` (`unit_system_controller.py`) green; retry from `COMPLETED` or `CANCELLED` is not covered by a dedicated test, recorded under the retry row in [Scenario evidence](#scenario-evidence). | @raka | None | 2026-09-15 |
| P0-CTRL | FR-002 | Sequential one-job controller (conflict / cancel / retry) | P0 | Done | `unit_system_controller.py` is green with 13 tests at `fa19c37`; its name predates the per-FR split and is kept as the controller's tracking id. | @raka | None | 2026-09-15 |
| SYSTEM-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Done | All 15 scenarios mapped to named tests in [Scenario evidence](#scenario-evidence), plus one extra row for the unsupported-extension rejection the same input path covers, and re-run green at `22d5626` (95 tests). 10 rows are asserted outright; 6 hold a Proxy for the scenario's wording (a stage captured through a progress callback, an envelope assembled in another module). Nothing is claimed as automated on nothing. | @raka | None | 2026-09-15 |
| SYSTEM-02 | FR-006 | `CLEANUP_FAILED` is declared and never raised | P0 | Done | Closed at `22d5626` by keeping the enum and the FRD error table and moving the implementation to match them: `agent_system_orchestrator.py::_cleanup` catches the workspace failure, logs it, and records it against the run under `SystemErrorCode.CLEANUP_FAILED` with the stage that was running, and `utility_orphan_cleanup.py` reports the start-of-process sweep failures with the same identifier. Acceptance tests: `unit_system_run_lifecycle.py::test_cleanup_failure_is_recorded_alongside_the_real_result` and `::test_cleanup_failure_on_a_cancelled_run_reports_that_stage`. | @raka | SYSTEM-01 | 2026-09-15 |
| SYSTEM-03 | § Test Scenarios | `ANIMATING` is emitted but never observed by a test | P1 | Done | Closed at `695acf2`: `unit_system_run_lifecycle.py::test_every_documented_in_flight_stage_is_observed_by_evidence` records every documented in-flight stage through the evidence sink and asserts `ANIMATING` is captured in script order, between planning and compositing. Re-run green at branch tip `008bae7`. | @raka | SYSTEM-01 | 2026-09-16 |
| SYSTEM-04 | FR-006 | `smoke_orphan_cleanup.py` collects zero tests | P2 | Done | Closed at `83e781e`: the file's import-time sweep became `test_prepare_sweeps_orphans_and_preserves_completed_runs` on `tmp_path`/`monkeypatch`, asserting legacy and new-format orphans are removed while a completed run, the venv and a symlink survive. `pytest modules/system/tests/smoke_orphan_cleanup.py --collect-only` → 1 test collected (was 0), so the sweep can now fail a gate. | @raka | None | 2026-09-16 |
| SYSTEM-05 | FR-006 | A mid-encode failure holds the compositor reservation for the life of the process | P0 | Done | Closed at `d06c1aa` on the release side. `iter_frames` brackets the one-video reservation inside a generator, so it is released only when the stream is exhausted or closed; when the encoder raises mid-stream the generator stays suspended and the `except Exception as exc` handler's traceback keeps it reachable, so nothing releases it and every later render on that process is refused with `A compositor pipeline already processes one video`. `CapabilitiesSystemPipeline.render` now closes the stream it composed in a `finally`. Evidence: `tests/unit_system_pipeline_reservation.py` — 3 tests, 2 of them fail against the pre-fix tree (harness strips the `close()` by literal block replace and restores it: `2 failed, 1 passed`) and all 3 pass with it; `pytest modules/system -q` → 108 passed. **The live brick was observed before the fix** (run accepted, then 12/12 later attempts refused minutes after a failed render, `/api` debug state `active: true` with no ffmpeg process alive). **The live cure is unverified**: the only benign mid-encode injection tried (deleting `scene-textures/` under a running job) did not fail the run — textures are served from the in-memory registry — so `4/4 post-failure renders completed` proves nothing about this fix. The event that actually killed run `44c9c604` mid-encode during the dashboard walkthrough is still unidentified, but one candidate is now excluded: a concurrent CLI render of the same fixture is not it. Measured at `ac64495` with an API render in flight, `psd render` in a separate process ran the whole fixture to completion (exit 0, `cli-second.mp4` 137,604 bytes) and the API run completed alongside it — separate processes hold separate reservations. | @raka | compositor `COMP-07` | 2026-09-16 |

## Scenario evidence

Each [FRD Test Scenario](FRD.md#test-scenarios) mapped to the test that carries it. `Kind`:
Automated — a named test asserts the scenario; Proxy — a named test asserts a stand-in
measurement for the scenario's claim; Manual — a human must check it; Gap — nothing asserts it.
`Last verified` pins the commit whose tree the whole suite ran green on
(`PSD_RASTER_BACKEND=cpu pytest modules/system -q` → 95 passed at `22d5626`, 76 at
`fa19c37`).

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| Default configuration loads with PRD-aligned output defaults | Automated | `tests/unit_system_configuration.py` | `test_certified_defaults_apply_without_any_config_file` | `22d5626` |
| Invalid configuration is rejected before render start | Automated | `tests/unit_system_configuration.py`, `tests/unit_system_pipeline_config.py` | `test_locked_output_spec_fields_are_rejected`, `test_locked_field_is_rejected_from_discovered_config`, `test_unknown_config_key_is_rejected`, `test_cleanup_on_failure_must_be_boolean`, `test_locked_fields_cannot_be_reached_from_a_config_file` | `22d5626` |
| A render request with missing input path is rejected before planning | Automated | `tests/unit_system_workspace_config_dirs.py` | `test_missing_input_is_rejected_before_any_run_folder` | `22d5626` |
| A render request with an unsupported input extension is rejected | Automated | `tests/unit_system_workspace_config_dirs.py` | `test_unsupported_input_extension_is_rejected` | `22d5626` |
| All documented states are observable in a P0 integration test | Proxy | `tests/unit_system_controller.py`, `tests/unit_system_run_lifecycle.py`, `modules/renderer/tests/integration_compositor_renderer_mp4.py`, `modules/api/tests/unit_api_controller.py` | IDLE: `test_controller_reports_idle_before_first_run`; FAILED then COMPLETED: `test_controller_retry_uses_fresh_run_identity`; CANCELLED: `test_controller_cancellation_cleans_partial_output`; VALIDATING: `test_api_start_render_returns_handle`; every in-flight stage including `ANIMATING`, captured in script order through the real controller and evidence sink: `test_every_documented_in_flight_stage_is_observed_by_evidence` (`695acf2`). Proxy because that walk replays a scripted `StagedPipeline` rather than a real render; `test_system_pipeline_renders_fixture_psd_to_mp4` supplies real PLANNING/COMPOSITING/ENCODING/COMPLETED | `22d5626`, in-flight stages at `695acf2` |
| A second render is rejected while the first render is active | Automated | `tests/unit_system_controller.py` | `test_controller_rejects_second_active_run` | `22d5626` |
| Active-run rejection does not mutate or cancel the active run | Automated | `tests/unit_system_controller.py` | `test_controller_rejects_second_active_run` (the first run still cancels to `CANCELLED` after the rejection) | `22d5626` |
| Progress is monotonic and includes stage, current value, total value, percentage, message | Automated | `tests/unit_system_controller.py`, `tests/unit_system_progress_terminal_state.py` | `test_progress_is_monotonic`, `test_failed_run_percentage_never_rises_above_the_frozen_value` | `22d5626` |
| Progress can be consumed by CLI and Web API / dashboard surfaces | Proxy | `modules/api/tests/unit_api_controller.py` | `test_api_progress_and_result_after_slow_run`, `test_api_unknown_run_progress_returns_404`. The CLI side is an open item in the WP-06 progress work, so the scenario is not yet closed here | `22d5626` |
| Cancellation removes partial output and exposes `CANCELLED` | Automated | `tests/unit_system_controller.py`, `tests/unit_system_run_lifecycle.py`, `modules/renderer/tests/unit_renderer_encoder_robustness.py` | `test_controller_cancellation_cleans_partial_output`, `test_live_cancel_removes_partial_output` | `22d5626` |
| Failure exposes an actionable message, error identifier, and log context | Proxy | `tests/unit_system_controller.py`, `tests/unit_system_run_lifecycle.py`, `tests/unit_system_progress_terminal_state.py` | `test_controller_cancellation_cleans_partial_output` (asserts the evidence log holds the error), `test_failure_before_any_active_progress_reports_zero_percent`. The error code and message travel on the `SystemControllerError` the same suite raises | `22d5626` |
| Encoding failure is reported as failure and does not leave a partial MP4 as completed output | Proxy | `tests/unit_system_controller.py`, `modules/renderer/tests/unit_renderer_lifecycle.py` | `test_controller_retry_uses_fresh_run_identity` (failing pipeline ends `FAILED`, never `COMPLETED`), `test_zero_total_frames_fails_before_encoder_spawn`, `test_failure_path_releases_every_resource_and_keeps_original_error` | `22d5626` |
| Retry after `COMPLETED`, `FAILED`, or `CANCELLED` starts a clean new run | Proxy | `tests/unit_system_controller.py` | `test_controller_retry_uses_fresh_run_identity` covers `FAILED`; `COMPLETED` and `CANCELLED` retry is asserted through `test_controller_rejects_second_active_run` (terminal states accept a new start) rather than a dedicated retry test | `22d5626` |
| Temporary state from a previous run does not leak into the next run | Automated | `tests/unit_system_progress_terminal_state.py`, `tests/unit_system_run_lifecycle.py`, `tests/unit_orphan_cleanup.py`, `tests/unit_system_pipeline_reservation.py` | `test_reset_clears_the_frozen_percentage_for_a_reused_run_id`, `test_orphan_without_mp4_is_removed`, `test_non_orphan_with_mp4_preserved`, `test_render_after_a_failed_encode_is_not_refused` (a failed run must not leave the compositor reservation held) | `22d5626` for the first three, `d06c1aa` for the reservation |
| No queue, scheduler, distributed lock, or remote service is required for P0 | Automated | `tests/unit_system_controller.py` | `test_system_root_does_not_require_redis` | `22d5626` |
| `ENCODING` is observable while the Renderer works, without System owning FFmpeg | Proxy | `modules/renderer/tests/integration_compositor_renderer_mp4.py`, `tests/unit_system_pipeline_config.py` | `test_system_pipeline_renders_fixture_psd_to_mp4` captures the `ENCODING` stage through the progress callback; `test_injected_preset_reaches_the_renderer` shows System only forwards encoder parameters | `22d5626` |

Every documented stage now reaches the evidence sink in at least one named test, including
`ANIMATING` since `695acf2`. The row stays a Proxy because the full-sequence walk replays a
scripted `StagedPipeline`; no single test drives one real render through every state.

## Blockers

None.

## Dependencies

`SYSTEM-02`'s enum lives in `modules/shared` (`taxonomy_system_error.py`); both it and this FRD's error table already named the code, so closing the row moved only the implementation (`22d5626`).

`SYSTEM-05`'s reservation is owned by the compositor (`agent_compositor_orchestrator.py::iter_frames` brackets it inside a generator). The release was made in System because System composes the stream and is the only party that can close it when the renderer abandons it mid-run, so the row sits here and depends on compositor `COMP-07`, which the same walkthrough exposed.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `pytest modules/system -q` → 108 passed at `d06c1aa` (95 at `22d5626`, then the lifecycle, scenario-coverage, and `SYSTEM-05` reservation suites); full module suite `pytest modules/ -q` → 740 passed, 3 skipped at the same tree. This module has no `benches/` directory. |
| Type gate | Done | `mypy --config-file mypy-system.ini modules/system/src modules/shared/src/system` now runs in the `ci.yml` Lint job as of root `WS-03`/`WS-04` closure at `c418256`. |
| Scenario evidence | Done | All 15 FRD Test Scenarios carry named tests in [Scenario evidence](#scenario-evidence), re-run green at `22d5626`. 10 rows are Automated, 6 are Proxy — the full-state row is a Proxy because its sequence walk replays a scripted pipeline, not a real render. `SYSTEM-03` closed the last unobserved stage (`ANIMATING`) at `695acf2`; the reservation half of the no-state-leak row is asserted at `d06c1aa`. |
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
| 2026-09-15 | FR-004: terminal non-`COMPLETED` runs freeze at the last active percentage (`9f4385a`); FR-007: `prepare()` honours configured `output_dir`/`workspace_dir` (`9f4385a`) | @raka |
| 2026-09-15 | SYSTEM-01 closed: 15 scenarios mapped to named tests and re-run green at `fa19c37`; `SYSTEM-03` (unobserved `VALIDATING`/`ANIMATING`) and `SYSTEM-04` (empty smoke file) opened from the same pass | @raka |
| 2026-09-15 | WP-02 run lifecycle landed (`22d5626`): `SYSTEM-02` closed, 95 tests green, whole scenario table re-verified at that hash. Spawn rollback, per-stage `SystemStageTimeouts`, bounded `wait_for_completion`, best-effort evidence with a terminal flush, and progress reset are now asserted in `unit_system_run_lifecycle.py` | @raka |
| 2026-09-16 | Merged-plan rows closed: `SYSTEM-04` at `83e781e` (smoke script collected 0 tests → 1 collected test that can fail a gate), `SYSTEM-03` at `695acf2` (`ANIMATING` now asserted through the evidence sink). The orphan sweep also stopped destroying completed-run evidence at `008bae7` (merged-plan `X-C5`): it now requires that no `log/*.jsonl` record reports a completed render. `pytest modules/system -q` → 105 passed at branch tip `008bae7` | @raka |
| 2026-09-16 | `SYSTEM-05` opened and closed on the release side at `d06c1aa`: `CapabilitiesSystemPipeline.render` now closes the compositor stream it composed, so an encoder that dies mid-run releases the one-video reservation instead of refusing every later render for the life of the process. The brick was observed live before the fix; the cure is unit-proven (2 of 3 tests red without the `close()`) and still unobserved live. Scenario table re-verified at that hash — the full-state row's `ANIMATING` gap is gone, the no-state-leak row gained the reservation test — and the stale `Next Action`, `smoke_orphan_cleanup` and count claims were corrected against `83e781e`/`695acf2` | @raka |
