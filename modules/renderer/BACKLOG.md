# Feature Backlog: Renderer

FRD: [FRD.md](FRD.md)
State: In Progress
Health: At Risk
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-004 shipped and green — `pytest modules/renderer -q` → 77 passed at `b8a624d` (2026-09-15); the compositor → renderer → MP4 path is covered by `integration_compositor_renderer_mp4.py`, whose `test_system_pipeline_renders_fixture_psd_to_mp4` was the slowest workspace test when timed 2026-09-15 under the CI cpu backend (13.28s and 13.91s, not re-timed since). Under `PSD_RASTER_BACKEND=cpu` — the setting CI pins (root `WS-09`) — the same 77 collect as 74 passed + 3 skipped in 15.35s: the 3 GPU-path regressions never run on CI, with the skip markers at `regression_renderer_gpu_rasterizer_thread.py:52` and `:78`.
- In Progress: None
- Blocked: None
- Next Action: Write the scenario-to-test mapping and re-run it as recorded evidence (RENDER-01).

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| RENDER-FR-001 | FR-001 | Render context and driver capability | P0 | Done | `contract_renderer_wiring.py`, `unit_renderer_gpu_pipeline_state.py` and the thread-affinity regressions `regression_renderer_egl_thread_affinity.py` / `regression_renderer_gpu_rasterizer_thread.py` green inside the 77-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| RENDER-FR-002 | FR-002 | Texture and surface manager capability | P0 | Done | `unit_renderer_surface_cache.py`, `unit_renderer_gpu_texture_lru.py` and `unit_renderer_dedup_raster_key.py` green; the unified surface caches were hardened after the PR #61 review as `ba8a4f1` (2026-09-15). | @raka | None | 2026-09-15 |
| RENDER-FR-003 | FR-003 | Frame rasterizer capability | P0 | Done | `unit_renderer_frame_rasterizer.py` asserts golden pixel values and `regression_renderer_pipeline_size_invariant.py` pins the invariant, both inside the 77-test run. | @raka | None | 2026-09-15 |
| RENDER-FR-004 | FR-004 | Video encoder capability | P0 | Done | `unit_renderer_encoder_robustness.py` and `unit_renderer_lifecycle.py` green inside the 77-test run. | @raka | None | 2026-09-15 |
| RENDER-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Ready | The module suite is green (77 tests at `b8a624d`) but none of the 8 declared scenarios has a written-down or re-run scenario-to-test mapping. | Unassigned | None | 2026-09-15 |
| RENDER-02 | § Test Scenarios | Determinism scenario has no run-twice-and-compare test | P0 | Ready | Golden pixels are asserted per frame and the integration path renders once; nothing hashes two MP4 outputs and compares them. | Unassigned | RENDER-01 | 2026-09-15 |
| RENDER-03 | § Test Scenarios | Memory-flatness scenario has no measurement | P0 | Ready | `benches/` covers throughput only; no assertion bounds RSS across a multi-thousand-frame stream. | Unassigned | RENDER-01 | 2026-09-15 |

## Blockers

None.

## Dependencies

None — `RENDER-02` and `RENDER-03` are scenario-evidence work that follows the `RENDER-01` mapping.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 77 functional tests green at `b8a624d` on the GPU path; under CI's `PSD_RASTER_BACKEND=cpu` the same collect is 74 passed + 3 skipped in 15.35s (`WS-09`). The single bench (`benches/bench_frame_rasterizer.py`) is out of the gate since root `WS-07` (`7950553`). |
| Type gate | Ready | Renderer is not in the CI mypy scope (root `WS-03`); `mypy-renderer.ini` exists but no gate reads it (root `WS-04`). |
| Scenario evidence | Ready | FRD declares 8 Test Scenarios, none self-checked at authoring; `RENDER-01`..`RENDER-03` are the open gaps, including determinism — the reason this feature's Health is At Risk. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Unified surface caches hardened after PR #61 review (`ba8a4f1`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 77 tests re-run green at `b8a624d`; cpu collect 74 passed + 3 skipped in 15.35s (`WS-09`); pipeline test timed 13.28s / 13.91s | @raka |
| 2026-09-15 | Health recorded as At Risk: three open scenario-evidence gaps incl. determinism | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done rows | @raka |
