# BACKLOG — Scripting

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-24

## Progress Overview

FR-SCRIPTING-001..FR-SCRIPTING-004 shipped and green — `pytest modules/scripting -q` → 94 passed at `6c72ec4` (2026-09-17); 14 benchmark tests across 4 files in `benches/` run outside the pass/fail gate since `7950553`. The recorded count was 81 at `b8a624d`, and the 7 extra tests are new: a lone-layer PSD is now classified as the background and its timeline holds the 1.0 s intro instead of producing zero frames, with 2 tests in `acceptance_fr002_classify_layers.py` and 2 in `acceptance_fr003_sequential_timing.py` (`9f4385a`); the invalid-input paths read committed `fixtures/corrupt.psd` and `fixtures/empty.psd` instead of mocks, adding 2 tests in `unit_scripting_psdtools_negative_paths.py` (`fa19c37`); and `unit_scripting_alternation.py::TestDeterministicDirections::test_side_name_does_not_override_vertical_content_geometry` — previously defined after `unittest.main()` inside the `__main__` guard, so pytest never collected it and running the file directly never reached it — sits inside the class and counts. The count then moved 88 → 94 after the 2026-09-17 consolidation plan: new tests `test_layer_alpha_oversized_bounds_degrade_to_none` (T2 raster cap), `test_runtime_error_from_open_surfaces_as_psd_parse_error` (T7 RuntimeError wrap), `TestManifestWriteFailure::test_unwritable_output_dir_raises_oserror_without_partial_file` (T14 write-failure), and the relocated main-guard test in `unit_scripting_manifest_writer.py` (T5). In Progress: None. Blocked: None. Nothing open in this module. The 2026-09-17 consolidation plan (`.agents/plans/scripting/CONSOLIDATED_scripting_20260917-140510.md`) closed every remaining open item. FR-SCRIPTING-002 states the single-layer rule, and FR-SCRIPTING-003 now documents the 1.0 s intro hold and the t=0 start of an all-static document (plan item 4.9), which `test_fr003_background_only_timeline_holds_the_intro_duration` already asserted. Known scanner defect (root `WS-20`): `lint-arwaky-cli scan .` reports AES601 `protocol_count_mismatch` at `modules/scripting/FRD.md:26` ("declares 4 requirements but 0 protocol classes"). The 5 scripting ABCs live in `modules/shared/src/scripting/contract_*.py`; the rule only counts classes inside `modules/<feature>/`, so the finding disappears when scanning `modules/` directly. Tracked upstream, no in-repo code fix.

## Roll-up Verification

| Row | State | Evidence |
| --- | --- | --- |
| `modules/scripting` | Done | `python3.14 -m pytest modules/scripting/tests -q --tb=short` → **94 passed**. Executed with `PSD_RASTER_BACKEND=cpu` and a test-only EGL/GL loader shim for eager imports (no GPU path used). Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |

## Backlog Status

### FR-SCRIPTING-001: Read and validate one PSD

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr001_validate_psd.py`, `unit_scripting_psdtools_adapter.py` and `unit_scripting_psdtools_negative_paths.py` green inside the 88-test run at `fa19c37`. The corrupt and zero-layer cases now read `fixtures/corrupt.psd` and `fixtures/empty.psd` rather than in-test fakes.  Current gate: `python3.14 -m pytest modules/scripting/tests -q --tb=short` → 94 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SCRIPTING-002: Extract and classify layers

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr002_classify_layers.py` (incl. `TestAcceptanceFR002SingleLayerIsBackground`), `unit_scripting_layer_classifier.py` and `unit_scripting_visibility_mapping.py` green inside the 88-test run. A one-layer PSD yields `ZLayer.BOTTOM` and a `BACKGROUND` classification with no reveal (`9f4385a`).  Current gate: `python3.14 -m pytest modules/scripting/tests -q --tb=short` → 94 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SCRIPTING-003: Calculate sequential timing

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr003_sequential_timing.py` (incl. `TestAcceptanceFR003BackgroundOnlyTimeline`, which pins the 1.0 s intro hold) and `unit_scripting_timeline_calculator.py` green inside the 88-test run.  Current gate: `python3.14 -m pytest modules/scripting/tests -q --tb=short` → 94 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SCRIPTING-004: Write a manifest

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr004_write_manifest.py`, `unit_scripting_manifest_writer.py` and `unit_scripting_manifest_motion.py` green inside the 88-test run. The manifest duration is the timeline's configured duration, so a reveal-free timeline still writes a positive total frame count (`9f4385a`).  Current gate: `python3.14 -m pytest modules/scripting/tests -q --tb=short` → 94 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
