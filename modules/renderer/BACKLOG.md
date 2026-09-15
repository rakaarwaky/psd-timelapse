# BACKLOG — Renderer

Real condition of `modules/renderer`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — rasterization and H.264 encoding stage.

Last verified: `develop @ 1633e52`, 2026-09-15 — `pytest modules/renderer -q` →
**50 passed** (49 functional + 1 benchmark). Slowest single test in the workspace:
`integration_compositor_renderer_mp4.py::test_system_pipeline_renders_fixture_psd_to_mp4`
— a real PSD through a real FFmpeg encode, timed 13.8s and 11.4s on two full-suite
runs the same day.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Frame rasterizer, surface cache, GPU pipeline state, encoder lifecycle | ✅ Done | 49 tests pass across 10 files, incl. `unit_renderer_frame_rasterizer.py` (golden pixel values), `unit_renderer_encoder_robustness.py`, `unit_renderer_lifecycle.py` |
| EGL/GPU thread-affinity regressions | ✅ Done | `regression_renderer_egl_thread_affinity.py`, `regression_renderer_gpu_rasterizer_thread.py` |
| Compositor → Renderer → MP4 integration | ✅ Done | `integration_compositor_renderer_mp4.py` |
| Benchmarks | ✅ Present | 1 test in `benches/bench_frame_rasterizer.py`, counted inside the 50 above |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| RENDER-01 | None of the 8 FRD scenarios carries individually recorded evidence | ⬜ Open | Module suite is green; the mapping has not been written down or re-run |
| RENDER-02 | The determinism scenario ("identical input streams produce identical MP4 outputs") has no run-twice-and-compare test | ⬜ Open | `unit_renderer_frame_rasterizer.py` asserts golden pixels per frame, not encoded output; the integration path renders once. Nothing hashes two outputs and compares them |
| RENDER-03 | Memory-flatness scenario has no measurement | ⬜ Open | `benches/` covers throughput; no assertion bounds RSS across a multi-thousand-frame stream |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 8 scenarios, none self-checked at authoring time.
Module suite is green (49 functional tests); see RENDER-01 for the mapping gap.
