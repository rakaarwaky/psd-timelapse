# Feature Backlog: Scripting

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-001..FR-004 shipped and green — `pytest modules/scripting -q` → 94 passed at `6c72ec4` (2026-09-17); 14 benchmark tests across 4 files in `benches/` run outside the pass/fail gate since `7950553`. The recorded count was 81 at `b8a624d`, and the 7 extra tests are new: a lone-layer PSD is now classified as the background and its timeline holds the 1.0 s intro instead of producing zero frames, with 2 tests in `acceptance_fr002_classify_layers.py` and 2 in `acceptance_fr003_sequential_timing.py` (`9f4385a`); the invalid-input paths read committed `fixtures/corrupt.psd` and `fixtures/empty.psd` instead of mocks, adding 2 tests in `unit_scripting_psdtools_negative_paths.py` (`fa19c37`); and `unit_scripting_alternation.py::TestDeterministicDirections::test_side_name_does_not_override_vertical_content_geometry` — previously defined after `unittest.main()` inside the `__main__` guard, so pytest never collected it and running the file directly never reached it — sits inside the class and counts. The count then moved 88 → 94 after the 2026-09-17 consolidation plan: new tests `test_layer_alpha_oversized_bounds_degrade_to_none` (T2 raster cap), `test_runtime_error_from_open_surfaces_as_psd_parse_error` (T7 RuntimeError wrap), `TestManifestWriteFailure::test_unwritable_output_dir_raises_oserror_without_partial_file` (T14 write-failure), and the relocated main-guard test in `unit_scripting_manifest_writer.py` (T5).
- In Progress: None
- Blocked: None
- Next Action: Nothing open in this module. The 2026-09-17 consolidation plan (`.agents/plans/scripting/CONSOLIDATED_scripting_20260917-140510.md`) closed every remaining open item. FR-002 states the single-layer rule, and FR-003 now documents the 1.0 s intro hold and the t=0 start of an all-static document (plan item 4.9), which `test_fr003_background_only_timeline_holds_the_intro_duration` already asserted.
- Known scanner defect (root `WS-20`): `lint-arwaky-cli scan .` reports AES601 `protocol_count_mismatch` at `modules/scripting/FRD.md:26` ("declares 4 requirements but 0 protocol classes"). The 5 scripting ABCs live in `modules/shared/src/scripting/contract_*.py`; the rule only counts classes inside `modules/<feature>/`, so the finding disappears when scanning `modules/` directly. Tracked upstream, no in-repo code fix.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SCRIPT-FR-001 | FR-001 | Read and validate one PSD | P0 | Done | `tests/acceptance_fr001_validate_psd.py`, `unit_scripting_psdtools_adapter.py` and `unit_scripting_psdtools_negative_paths.py` green inside the 88-test run at `fa19c37`. The corrupt and zero-layer cases now read `fixtures/corrupt.psd` and `fixtures/empty.psd` rather than in-test fakes. | @raka | None | 2026-09-15 |
| SCRIPT-FR-002 | FR-002 | Extract and classify layers | P0 | Done | `tests/acceptance_fr002_classify_layers.py` (incl. `TestAcceptanceFR002SingleLayerIsBackground`), `unit_scripting_layer_classifier.py` and `unit_scripting_visibility_mapping.py` green inside the 88-test run. A one-layer PSD yields `ZLayer.BOTTOM` and a `BACKGROUND` classification with no reveal (`9f4385a`). | @raka | None | 2026-09-15 |
| SCRIPT-FR-003 | FR-003 | Calculate sequential timing | P0 | Done | `tests/acceptance_fr003_sequential_timing.py` (incl. `TestAcceptanceFR003BackgroundOnlyTimeline`, which pins the 1.0 s intro hold) and `unit_scripting_timeline_calculator.py` green inside the 88-test run. | @raka | None | 2026-09-15 |
| SCRIPT-FR-004 | FR-004 | Write a manifest | P0 | Done | `tests/acceptance_fr004_write_manifest.py`, `unit_scripting_manifest_writer.py` and `unit_scripting_manifest_motion.py` green inside the 88-test run. The manifest duration is the timeline's configured duration, so a reveal-free timeline still writes a positive total frame count (`9f4385a`). | @raka | None | 2026-09-15 |
| SCRIPT-01 | FR-001 | No corrupt or zero-layer PSD fixture for the invalid-input scenarios | P0 | Done | `fixtures/corrupt.psd` (first 64 bytes of `sycan-pants.psd`: valid `8BPS` signature, truncated header, no layer or image sections) and `fixtures/empty.psd` (`psd-tools` document, correct header, 32 × 32 canvas, zero layers) are committed and `tests/unit_scripting_psdtools_negative_paths.py` reads them instead of in-test fakes (`fa19c37`). | @raka | None | 2026-09-15 |
| SCRIPT-02 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Done | All 8 scenarios mapped to named tests in [Scenario evidence](#scenario-evidence) and re-run green. | @raka | None | 2026-09-15 |
| SCRIPT-03 | FRD wording | 2026-09-15 owner ruling: code kept as-is, FRD wording corrected | P1 | Done | Six docs-only amendments, no code behavior change: (RC-1) FR-003 states `NONE = 0.0s` is the *reveal* duration and the manifest `duration` of a static layer is its *visibility window* (full timeline); (RC-2) FR-002 states the PSD eye-toggle is authoritative for visibility and "visible throughout" applies to a *visible* background; (RC-3) FR-004 adds that `visible` (initial PSD state) AND `visible_range` (action window) must both be true for a layer to render at a frame; (TR-1) API Contract table labels itself capability-operations-only and gains orchestrator aggregate rows (`validate_psd`, `classify_layers`, `generate_timeline`, `generate_manifest`, `orchestrate` plus `parse_psd`) matching `agent_scripting_orchestrator.py`; (TR-2) FR-004 layer-entry list gains the `sequence_folder` field as emitted by `capabilities_scripting_manifest_writer.py`; (LI-2) docstring in `tests/unit_scripting_psdtools_adapter.py` corrected: psd-tools yields layers bottom-to-top. Evidence: the FRD diff in this commit (base `e8066df`; wording only, no code behavior change); `pytest modules/scripting/tests/unit_scripting_psdtools_adapter.py -q` → 19 passed. | @raka | None | 2026-09-17 |
| SCRIPT-04 | T2/S2/R-1 | Per-layer raster pixel cap (decompression-bomb guard) | P1 | Done | `MAX_LAYER_RASTER_PIXELS = 64_000_000` in `modules/shared/src/scripting/taxonomy_scripting_constant.py`; `layer_alpha` in `utility_scripting_geometry.py` skips `topil()` when the layer bbox exceeds the cap, degrading to the axis-aligned bbox; `test_layer_alpha_oversized_bounds_degrade_to_none` pins the skip path (200000x400 mock layer, `topil` never called). Merged at `8dadc88`. | @raka | None | 2026-09-17 |
| SCRIPT-05 | T7/F1 | Parse-path errors unified as `PsdParseError` | P1 | Done | `_cached_open_psd` and `_load_psd` in `capabilities_psdtools_adapter.py` now wrap parse failures as `PsdParseError` with the raw psd-tools cause chained on `__cause__`; `FileNotFoundError`, `PsdParseError`, and `PsdValidationError` re-raise untouched; `test_runtime_error_from_open_surfaces_as_psd_parse_error` pins the `RuntimeError` → `PsdParseError` chain. Merged at `7842916`. | @raka | None | 2026-09-17 |
| SCRIPT-06 | T8/U1 | CLI zero-layer rejection exits 2 with `validation-failed` | P1 | Done | `agent_scripting_orchestrator.py::validate_psd` raises `PsdValidationError` on zero-layer input; `CliErrorCode.VALIDATION_FAILED` ("validation-failed") added in `modules/shared/src/cli/taxonomy_cli_vo.py`; `DiagnosticsCommand._describe` maps `PsdValidationError` to that code; `root_cli_main_entry.py` catches it and exits 2; `test_zero_layer_fixture_surfaces_the_validation_code` in `unit_cli_error_envelope.py` pins the envelope. Merged at `a7be0bc`. | @raka | None | 2026-09-17 |
| SCRIPT-07 | T10/O-1 | Per-layer parse breadcrumbs plus optional `stage_progress` callback | P2 | Done | `_process_layers` in `capabilities_psdtools_adapter.py` logs one `LOGGER_NAME` debug line per layer; `ScriptingOrchestrator.orchestrate` accepts an optional `stage_progress` callable emitting "parse", "classify", "timeline", "manifest" sub-steps. No System/Compositor wiring this cycle. Merged at `f2e1ea7`. | @raka | None | 2026-09-17 |
| SCRIPT-08 | T14/BF-1 | Manifest write-failure edge tested | P2 | Done | `TestManifestWriteFailure::test_orchestrate_unwritable_path_raises_and_writes_nothing` in `unit_scripting_manifest_writer.py`: chmods a temp dir to `0o555`, calls `orchestrate` with `output_path` inside it, asserts `OSError` and no file exists; skips when running as root. Merged at `26318c8`. | @raka | None | 2026-09-17 |
| SCRIPT-09 | T12/U2 | Inspect-latency profiling decision recorded | P3 | Done | `inspect` on the largest committed multi-layer fixture (`fixtures/sycan-front-shirt.psd`, 5.7 MB, 4 layers) measured 0.60 s / 0.68 s / 0.70 s wall-clock over three runs (median 0.68 s); under the ~2 s threshold; decision: accept current latency, no metadata-only gate this cycle. cProfile top-3: `_process_layers` 0.133 s, `_oriented_extent` 0.079 s, `oriented_extent` 0.079 s. Recorded in `packages/input/BACKLOG.md` as `INSPECT-LAT-001`. Merged at `1f7dda5`. | @raka | None | 2026-09-17 |
| SCRIPT-10 | T9/S2/D3 | Dead `build_scripting_feature` / `ensure_base_dirs` removed | P1 | Done | `build_scripting_feature` and the `ensure_base_dirs` call in `ScriptingContainer.__init__` removed from `root_scripting_container.py`; directory creation is owned by `capabilities_scripting_manifest_writer.py::create_scripting_manifest` (`os.makedirs(..., exist_ok=True)`); no external callers exist (CLI uses `ScriptingContainer().orchestrator` directly). Merged at `6fdb197`. | @raka | None | 2026-09-17 |

## Scenario evidence

Each [FRD Test Scenario](FRD.md#test-scenarios) mapped to the test that carries it. `Kind`:
Automated — a named test asserts the scenario; Proxy — a named test asserts a stand-in
measurement; Manual — a human must check it; Gap — nothing asserts it. `Last verified` pins the
commit whose tree ran green: `PSD_RASTER_BACKEND=cpu pytest modules/scripting -q` → 94 passed.

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| A multi-layer PSD fixture yields top-level layers in PSD bottom-to-top order in the manifest | Automated | `tests/unit_scripting_psdtools_adapter.py`, `tests/integration_scripting.py` | `test_ut_pa_01_first_index_is_bottom`, `test_ut_pa_02_last_index_is_topmost`, `test_ut_pa_03_middle_index_is_middle`, `test_fixture_manifest_preserves_order_and_sequential_ranges` | `6c72ec4` |
| The bottom-most layer becomes the first manifest entry and each subsequent layer follows file order | Automated | `tests/e2e_scripting.py`, `tests/integration_scripting.py` | `test_e2e_parse_prints_ordered_layer_names`, `test_fixture_manifest_preserves_order_and_sequential_ranges` | `6c72ec4` |
| The base layer can be classified as `NONE` and remains visible throughout the timeline | Automated | `tests/acceptance_fr002_classify_layers.py`, `tests/acceptance_fr003_sequential_timing.py`, `tests/acceptance_fr004_write_manifest.py` | `test_fr002_background_is_bottom_most_and_style_none`, `TestAcceptanceFR002SingleLayerIsBackground::test_fr002_lone_layer_classifies_as_background_with_no_reveal`, `TestAcceptanceFR003BackgroundOnlyTimeline::test_fr003_background_layer_carries_no_reveal_and_no_clip_hold`, `test_fr004_visibility_answerable_per_frame_without_psd` | `6c72ec4` |
| Animated layers have deterministic sequential, non-overlapping visible ranges | Automated | `tests/acceptance_fr003_sequential_timing.py` | `test_fr003_timeline_advances_sequentially_in_frames`, `test_fr003_total_frames_cover_full_timeline`, `test_fr003_p0_durations_and_clip_hold_per_layer` | `6c72ec4` |
| Manifest preserves names, bounds, visibility, z-order, animation type, direction, and timing | Automated | `tests/acceptance_fr004_write_manifest.py`, `tests/unit_scripting_manifest_motion.py`, `tests/unit_scripting_visibility_mapping.py` | `test_fr004_every_layer_carries_full_contract_fields`, `TestManifestAxisEmission::test_manifest_emits_direction_and_motion`, `TestVisibilityInManifest::test_hidden_psd_layer_reports_visible_false_in_manifest` | `6c72ec4` |
| Re-running the same input produces the same classification and source directions | Automated | `tests/acceptance_fr002_classify_layers.py`, `tests/unit_scripting_alternation.py` | `test_fr002_classification_is_deterministic_across_runs`, `TestDeterministicDirections::test_background_is_static_and_semantic_directions_are_stable`, `test_diagonal_brush_classification_is_preserved`, `test_side_name_does_not_override_vertical_content_geometry` | `6c72ec4` |
| Invalid input and invalid bounds fail with actionable errors | Automated | `tests/acceptance_fr001_validate_psd.py`, `tests/unit_scripting_psdtools_adapter.py`, `tests/unit_scripting_psdtools_negative_paths.py` | `test_fr001_rejects_missing_file_with_file_not_found`, `test_ut_pa_40_zero_bounds_layer_stops_with_actionable_error`, `test_truncated_header_fixture_raises_structured_error`, `test_zero_layer_fixture_is_rejected_by_the_orchestrator`, `test_corrupt_psd_fails_through_orchestrator_without_manifest` | `6c72ec4` |
| `.psb` and `.pdd` inputs are rejected with a clear unsupported-extension message | Automated | `tests/unit_scripting_psdtools_negative_paths.py`, `tests/acceptance_fr001_validate_psd.py` | `test_psb_extension_keeps_unsupported_message`, `test_pdd_extension_keeps_unsupported_message`, `test_fr001_rejects_unsupported_extension` | `6c72ec4` |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 94 functional tests green at `6c72ec4`; benches (14 tests, 4 files) out of the gate since root `WS-07` (`7950553`). |
| Type gate | Done | CI mypy covers `modules/scripting/src`; the Lint gate now spans every source tree (root `WS-03` closed at `c418256`); clean at `6c72ec4`. |
| Scenario evidence | Done | All 8 FRD Test Scenarios carry named tests in [Scenario evidence](#scenario-evidence), re-run green at `6c72ec4`. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-10-11 | AES601 `protocol_count_mismatch` scanner defect recorded against this FRD line 26 (root `WS-20`); contracts live in `modules/shared/src/scripting/` (CLI is surface-only, its aggregates sit in the other shared trees), verified with lint-arwaky 3.9.0 at `fae0447` | @raka |
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 81 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
| 2026-09-15 | FR-002/FR-003: single-layer PSD is the background and an all-static timeline holds the 1.0 s intro (`9f4385a`); FR-001 negative paths moved onto committed `fixtures/corrupt.psd` and `fixtures/empty.psd`, orphaned alternation test moved inside its class by the salvage commit `d0f44f5` so pytest collects it — 81 → 88 tests, SCRIPT-01 and SCRIPT-02 closed | @raka |
| 2026-09-16 | X-A2n: capability classes renamed to the `Capabilities*` convention (`CapabilitiesPsdToolsAdapter`, `CapabilitiesScriptingManifestWriter`); wiring, tests, benches and FRD prose follow — 88 tests green, architecture scan 0 findings (`8ab440c`) | @raka |
| 2026-09-17 | 2026-09-15 owner ruling applied as FRD wording + API-contract traceability amendments (SCRIPT-03); docs only, base `e8066df`, evidence recorded in the row — no test changes needed | @raka |
| 2026-09-17 | Consolidation plan executed: SCRIPT-04..10 closed; T2 raster cap, T7 PsdParseError wrapping, T8 validation-failed exit 2, T10 breadcrumbs + stage_progress, T12 inspect-latency decision, T13 G-2 risk (root BACKLOG WS-18), T14 write-failure test, T1 psd-tools floor, T3 Capabilities* renames, T4 FRD wording (SCRIPT-03), T5 main-guard relocation, T9 dead wiring removal all landed; module suite 88 → 94 passed at `6c72ec4` | @raka |
