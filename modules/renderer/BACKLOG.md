# BACKLOG — Renderer

FRD: [FRD](FRD.md)
Tier: P0
State: ⬜ Open
Next action: Write the scenario-to-test mapping and re-run it as recorded evidence (RENDER-01).
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/renderer -q` → 75 passed

Real condition of `modules/renderer`. Nothing here is a requirement, and nothing in
the FRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P0 — rasterization and H.264 encoding stage.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | Frame rasterizer, surface cache, GPU pipeline state, encoder lifecycle | P0 | ✅ Done | 75 tests pass at `62d1bf0` (unified surface caches hardened in PR #61), incl. `unit_renderer_frame_rasterizer.py` (golden pixel values), `unit_renderer_encoder_robustness.py`, `unit_renderer_lifecycle.py` | — |
| — | — | EGL/GPU thread-affinity regressions | P0 | ✅ Done | `regression_renderer_egl_thread_affinity.py`, `regression_renderer_gpu_rasterizer_thread.py` | — |
| — | — | Compositor → Renderer → MP4 integration | P0 | ✅ Done | `integration_compositor_renderer_mp4.py`; its `test_system_pipeline_renders_fixture_psd_to_mp4` was the slowest single test in the workspace when timed 2026-09-15 (13.8s and 11.4s on two full-suite runs); not re-timed since | — |
| — | — | Benchmarks | P0 | ✅ Done | 1 test in `benches/bench_frame_rasterizer.py`; out of the pass/fail gate since `7950553` (`WS-07`) | — |
| RENDER-01 | — | None of the 8 FRD scenarios carries individually recorded evidence | P0 | ⬜ Open | Module suite is green (75 functional tests at `62d1bf0`); the mapping has not been written down or re-run | — |
| RENDER-02 | — | The determinism scenario ("identical input streams produce identical MP4 outputs") has no run-twice-and-compare test | P0 | ⬜ Open | `unit_renderer_frame_rasterizer.py` asserts golden pixels per frame, not encoded output; the integration path renders once. Nothing hashes two outputs and compares them | — |
| RENDER-03 | — | Memory-flatness scenario has no measurement | P0 | ⬜ Open | `benches/` covers throughput; no assertion bounds RSS across a multi-thousand-frame stream | — |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 8 scenarios, none self-checked at authoring time.
Module suite is green (75 functional tests at `62d1bf0`); see RENDER-01 for the mapping gap.
