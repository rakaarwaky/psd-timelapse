# BACKLOG — Renderer

Real condition of `modules/renderer`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — rasterization and H.264 encoding stage.

Last verified: `develop @ dba2b35`, 2026-09-15 — `pytest modules/renderer -q` →
**77 passed in 6.70s**. Under `PSD_RASTER_BACKEND=cpu` (CI's setting) the same 77 collect
but report **74 passed, 3 skipped in 15.35s**: the forced CPU raster path costs this module
2.3× wall clock and drops the three GPU-path regressions, which means the CI gate never
exercises them (see `WS-09` in [../../BACKLOG.md](../../BACKLOG.md)). Slowest single test in
the workspace:
`integration_compositor_renderer_mp4.py::test_system_pipeline_renders_fixture_psd_to_mp4`
— a real PSD through a real FFmpeg encode, timed 13.28s and 13.91s on two runs under the CPU
backend.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Frame rasterizer, surface cache, GPU pipeline state, encoder lifecycle | ✅ Done | 77 tests pass on the GPU path; `unit_renderer_frame_rasterizer.py` (golden pixel values), `unit_renderer_encoder_robustness.py`, `unit_renderer_lifecycle.py`, `unit_renderer_surface_cache.py`, `unit_renderer_gpu_texture_lru.py`, `unit_renderer_surface_bomb_degrades.py` (added by `dba2b35`) |
| EGL/GPU thread-affinity and pipeline-size regressions | ✅ Done | `regression_renderer_egl_thread_affinity.py`, `regression_renderer_gpu_rasterizer_thread.py`, `regression_renderer_pipeline_size_invariant.py` |
| Compositor → Renderer → MP4 integration | ✅ Done | `integration_compositor_renderer_mp4.py` |
| Benchmarks | ✅ Present | 1 test in `benches/bench_frame_rasterizer.py`; not collected by the gate since `WS-07`. Run with `pytest modules/renderer/benches -o "python_files=bench_*.py"` |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| RENDER-01 | None of the 8 FRD scenarios carries individually recorded evidence | ⬜ Open | Module suite is green; the mapping has not been written down or re-run |
| RENDER-02 | The determinism scenario ("identical input streams produce identical MP4 outputs") has no run-twice-and-compare test | ⬜ Open | `unit_renderer_frame_rasterizer.py` asserts golden pixels per frame, not encoded output; the integration path renders once. Nothing hashes two outputs and compares them |
| RENDER-03 | Memory-flatness scenario has no measurement | ⬜ Open | `benches/` covers throughput; no assertion bounds RSS across a multi-thousand-frame stream |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 8 scenarios, none self-checked at authoring time.
Module suite is green (77 tests on the GPU path, 74 plus 3 GPU skips on CI's CPU backend);
see RENDER-01 for the mapping gap.
