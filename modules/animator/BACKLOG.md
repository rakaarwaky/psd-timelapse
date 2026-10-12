# Feature Backlog: Animator

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: QA verified at ddeba77
Last Updated: 2026-09-18

## Current Condition

- Done: FR-001..FR-003 shipped and green — `pytest modules/animator -q` → 38 passed at `ddeba77` (2026-09-18), up from 36: the 8 clip-mask clamp tests in `unit_animator_timeline.py` plus 2 per-layer `progress_callback` tests in `unit_animator_progress.py` (U-2, `5c21da7`). 7 benchmark tests across 3 files in `benches/` run outside the pass/fail gate since `7950553`. All 3 FRD Test Scenarios carry named tests in [Scenario evidence](#scenario-evidence).
- QA sweep at `9f60abc` (2026-09-17): 38 tests green, ruff clean, mypy clean, AES scan 0 findings. Includes T5 clamp 3-tuple refactor.
- Re-verified at `ddeba77` (2026-09-18): `PSD_RASTER_BACKEND=cpu pytest modules/animator -q` → 38 passed; `lint-arwaky-cli scan modules/animator` → 0 violations. Scenario-evidence `Last verified` cells re-pinned to `ddeba77`.
- In Progress: None
- Blocked: None
- Next Action: None open. `modules/animator/src` is now in the CI mypy scope (root `WS-03` closed at `c418256`), checked inline next to scripting and shared.
- Known scanner defect (root `WS-20`): `lint-arwaky-cli scan .` reports AES601 `protocol_count_mismatch` at `modules/animator/FRD.md:22` ("declares 3 requirements but 0 protocol classes"). The 4 protocol/aggregate ABCs live in `modules/shared/src/animator/contract_*.py`; the rule only counts classes inside `modules/<feature>/`, so the finding disappears when scanning `modules/` directly. Tracked upstream, no in-repo code fix.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| ANIM-FR-001 | FR-001 | Drag path animator | P0 | Done | `tests/acceptance_fr001_drag_path.py` and `unit_animator_paths.py` green inside the 38-test run at `ddeba77`. | @raka | None | 2026-09-18 |
| ANIM-FR-002 | FR-002 | Brush path animator | P0 | Done | `tests/acceptance_fr002_brush_path.py` green inside the 38-test run; the reveal-window arithmetic behind it, `compute_reveal_frame_range`, gained `tests/unit_animator_timeline.py` (8 tests) when the clip-mask clamp landed (`9f4385a`), and the clamp flag now returns as a 3-tuple (`ba79c80`). | @raka | None | 2026-09-18 |
| ANIM-FR-003 | FR-003 | Manifest writer | P0 | Done | `tests/acceptance_fr003_write_manifest.py` green inside the 38-test run, alongside `contract_animator.py`, `e2e_animator.py`, `integration_animator.py`, `smoke_animator.py` and `unit_animator_progress.py`. | @raka | None | 2026-09-18 |
| ANIM-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Done | All 3 scenarios mapped to named tests in [Scenario evidence](#scenario-evidence) and re-run green. | @raka | None | 2026-09-15 |

## Scenario evidence

Each [FRD Test Scenario](FRD.md#test-scenarios) mapped to the test that carries it. `Kind`:
Automated — a named test asserts the scenario; Proxy — a named test asserts a stand-in
measurement; Manual — a human must check it; Gap — nothing asserts it. `Last verified` pins the
commit whose tree ran green: `PSD_RASTER_BACKEND=cpu pytest modules/animator -q` → 38 passed at `ddeba77`.

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| Drag keyframes settle at PSD-native base-canvas coordinates | Automated | `tests/acceptance_fr001_drag_path.py`, `tests/unit_animator_paths.py` | `test_fr001_final_keyframe_holds_psd_native_center`, `test_fr001_keyframes_cover_every_frame_exactly_once`, `test_fr001_movement_starts_from_selected_source_edge`, `test_drag_ends_at_psd_native_layer_center`, `test_drag_supports_diagonal_source_direction` | `ddeba77` |
| Brush keyframes output deterministic reveal pressure/path data | Automated | `tests/acceptance_fr002_brush_path.py`, `tests/unit_animator_paths.py` | `test_fr002_output_is_deterministic_across_runs`, `test_fr002_pressure_monotonic_from_zero_to_full`, `test_fr002_opacity_stays_full_throughout_reveal`, `test_fr002_sweep_follows_longest_axis`, `test_brush_sweeps_along_longest_axis_with_monotonic_pressure` | `ddeba77` |
| Animator preserves scripting manifest layer order and metadata | Automated | `tests/acceptance_fr003_write_manifest.py`, `tests/integration_animator.py` | `test_fr003_ids_names_types_directions_carried_forward`, `test_fr003_frame_ranges_match_scripting_visible_ranges`, `test_fr003_written_json_round_trips_through_reader`, `test_composed_animator_preserves_metadata_and_target_geometry` | `ddeba77` |

Two rows the FRD scenario list does not carry, recorded here because both are this module's
output contract and both are asserted:

| Behaviour | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| A clip mask at least as long as the reveal window clamps to `span - 1` and logs once, instead of collapsing the window to its start | Automated | `tests/unit_animator_timeline.py` | `test_clip_mask_exactly_the_window_length_keeps_two_reveal_frames`, `test_clip_mask_longer_than_the_window_is_clamped_not_collapsed`, `test_single_frame_window_collapses_without_a_negative_clip`, `test_clamp_is_logged_once_per_process` | `ddeba77` |
| A zero-span frame range degrades instead of dividing by zero | Automated | `tests/unit_animator_paths.py` | `test_brush_zero_span_frame_range_clamps_to_full_pressure`, `test_drag_zero_span_frame_range_clamps_to_target_center` | `ddeba77` |
| Per-layer `progress_callback` fires `(current, total, layer_id)` for each layer in `calculate_timeline` | Automated | `tests/unit_animator_progress.py` | `test_progress_callback_fires_per_layer`, `test_progress_callback_is_optional` | `ddeba77` |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 38 functional tests green at `ddeba77`; benches (7 tests, 3 files) out of the gate since root `WS-07` (`7950553`). |
| Type gate | Done | `modules/animator/src` is checked in the `ci.yml` Lint job alongside scripting and shared, as of root `WS-03` closure at `c418256`. |
| Scenario evidence | Done | All 3 FRD Test Scenarios carry named tests in [Scenario evidence](#scenario-evidence), re-run green at `ddeba77`. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| ANIM-DEF-01 | FR-001 | Diagonal source directions compute `arc_strength` and `natural_arc` but neither branch in `_apply_arc` matches, so the arc is silently discarded. Observable behavior is linear. Documented at `DRAG_ARC_DISTANCE_RATIO` and `_apply_arc`. | P3 | Deferred | Recorded 2026-09-17; no code change. If a 4th animation type is added, revisit arc deflection. | @raka | None | 2026-09-17 |
| ANIM-DEF-02 | FR-002 | compute_reveal_frame_range does not validate full_start <= full_end or clip_duration >= 0. An inverted range or negative clip from a corrupt manifest produces a reveal window extending beyond full_end. Scripting validates ranges upstream; the Animator trusts its input contract. Add guards if corrupt-manifest scenarios surface in practice. | P3 | Deferred | Recorded 2026-09-17; owner ruled skip this cycle. | @raka | None | 2026-09-17 |
| ANIM-DEF-03 | FR-001/FR-002 | Keyframe generation is O(n) per layer with no MAX_KEYFRAME_COUNT ceiling. A malformed manifest with an enormous visible_range (for example 0 to 10 000 000) would allocate millions of keyframes before OOM. Scripting validates frame spans; the Animator trusts its input contract. Add a defensive ceiling (for example MAX_KEYFRAME_COUNT = 100_000) if the OOM scenario is confirmed. | P3 | Deferred | Recorded 2026-09-17; owner ruled skip this cycle. | @raka | None | 2026-09-17 |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-10-11 | AES601 `protocol_count_mismatch` scanner defect recorded against this FRD line 22 (root `WS-20`); contracts live in `modules/shared/src/animator/`, verified with lint-arwaky 3.9.0 at `fae0447` | @raka |
| 2026-09-18 | Backlog re-synced at `ddeba77`: test count 36→38 (U-2 progress tests), `Last verified` re-pinned to `ddeba77`, U-2 progress callback row added to scenario evidence | @raka |
| 2026-09-17 | QA sweep at `9f60abc` post-T5: 38 tests green, 0 AES violations | @raka |
| 2026-09-17 | U-2: per-layer progress_callback added to calculate_timeline/orchestrate (optional, backward-compatible) | @raka |
| 2026-09-17 | Clip-clamp latch moved from utility to orchestrator (AES404); compute_reveal_frame_range now returns 3-tuple (start, end, clamped) | @raka |
| 2026-09-17 | ANIM-DEF-01 recorded: diagonal arc limitation documented, no code change | @raka |
| 2026-09-17 | ANIM-DEF-02/03 recorded: defensive-guard known limitations documented, no code change | @raka |
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 28 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Clip-mask clamp in `compute_reveal_frame_range` plus 8 tests (`9f4385a`); 3 scenarios mapped and `ANIM-01` closed at `fa19c37` — 28 → 36 tests | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
| 2026-09-17 | QA sweep at `6c72ec4`: 36 tests, ruff/mypy/AES clean | @raka |
