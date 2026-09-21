# Feature Backlog: Renderer

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: QA verified at 0af2cd2
Last Updated: 2026-09-18

## Current Condition

- Done: FR-001..FR-004 shipped and green — `PSD_RASTER_BACKEND=cpu pytest modules/renderer -q` → 95 passed + 3 skipped at `0af2cd2` (2026-09-18), up from 76 passed + 3 skipped at `fa19c37`. The two additions are the FRD scenario evidence: `integration_renderer_determinism.py` hashes one fixture rendered twice and `integration_renderer_stream_memory.py` bounds `ru_maxrss` across a 2000-frame stream. The compositor → renderer → MP4 path is covered by `integration_compositor_renderer_mp4.py`, whose `test_system_pipeline_renders_fixture_psd_to_mp4` was the slowest workspace test when timed 2026-09-15 under the CI cpu backend (13.28s and 13.91s, not re-timed since). Under `PSD_RASTER_BACKEND=cpu` — the setting the PR gate pins (root `WS-09`) — the 3 skipped are the GPU-path regressions, which do not run on a PR, with the skip markers at `regression_renderer_gpu_rasterizer_thread.py:52` and `:78`. They do run nightly: `.github/workflows/nightly.yml` executes them on Mesa llvmpipe under `EGL_PLATFORM=surfaceless` and fails the job if any of them skips (`b357cc5`).
- In Progress: None
- Blocked: None
- Next Action: What this module still cannot assert is GPU-side GL texture residency over a long render — both host-side plane caches are now byte-bounded (`f0e9241`, `9307e05`), and the second needs a real GPU runner to close (owner-side `X-G2`). Per-plane clipping is resolved as of 2026-09-16 — the FRD no longer credits the rasterizer with clipping and the two dead `clip_bounds` fields are gone, so the claim is now owned upstream.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| RENDER-FR-001 | FR-001 | Render context and driver capability | P0 | Done | `contract_renderer_wiring.py`, `unit_renderer_gpu_pipeline_state.py` and the thread-affinity regressions `regression_renderer_egl_thread_affinity.py` / `regression_renderer_gpu_rasterizer_thread.py` green inside the 77-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| RENDER-FR-002 | FR-002 | Texture and surface manager capability | P0 | Done | `unit_renderer_surface_cache.py`, `unit_renderer_gpu_texture_lru.py` and `unit_renderer_dedup_raster_key.py` green; the unified surface caches were hardened after the PR #61 review as `ba8a4f1` (2026-09-15). | @raka | None | 2026-09-15 |
| RENDER-FR-003 | FR-003 | Frame rasterizer capability | P0 | Done | `unit_renderer_frame_rasterizer.py` asserts golden pixel values and `regression_renderer_pipeline_size_invariant.py` pins the invariant, both inside the 77-test run. | @raka | None | 2026-09-15 |
| RENDER-FR-004 | FR-004 | Video encoder capability | P0 | Done | `unit_renderer_encoder_robustness.py` and `unit_renderer_lifecycle.py` green inside the 77-test run. | @raka | None | 2026-09-15 |
| RENDER-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Done | All 8 scenarios mapped to named tests in [Scenario evidence](#scenario-evidence) and re-run green: 6 Automated, 2 Proxy, 0 Gap. X-T3 closed the former design-clip Gap with `test_design_only_clipping_never_clips_non_design_planes`. | @raka | None | 2026-09-15 |
| RENDER-02 | § Test Scenarios | Determinism scenario has no run-twice-and-compare test | P0 | Done | `tests/integration_renderer_determinism.py::test_rendering_one_fixture_twice_produces_identical_mp4` renders one fixture twice into separate run folders and compares SHA-256; gated on `PSD_RASTER_BACKEND=cpu` so CI reproducibility is the pinned condition (`0af2cd2`). | @raka | RENDER-01 | 2026-09-15 |
| RENDER-03 | § Test Scenarios | Memory-flatness scenario has no measurement | P0 | Done | `tests/integration_renderer_stream_memory.py::test_streaming_two_thousand_frames_keeps_memory_flat` streams 2000 frames through the real encoder and bounds `ru_maxrss` growth (`0af2cd2`). The GPU texture cache stays unmeasured — see the note under [Scenario evidence](#scenario-evidence). | @raka | RENDER-01 | 2026-09-15 |
| RENDER-04 | § Test Scenarios | `utility_gpu_rasterizer.py` carried EGL bootstrap, GL plumbing and the raster entry points in one 856-line file (merged-plan X-A4) | P1 | Done | Split at `38efc93` into the rasterizer (567 lines), `modules/shared/src/renderer/taxonomy_renderer_egl_vo.py` (317 — render-node discovery, display/config/surface creation, context bind and the PyOpenGL registration) and `taxonomy_renderer_gl_vo.py` (123 — uniform maps, quad geometry, buffer upload, scene-layer draw). `__all__` is byte-identical and all 9 exports still resolve from the rasterizer, so no call site changed. Both helpers sit in taxonomy, not utility: AES201 forbids `utility → utility`, so a module imported by the rasterizer utility cannot itself be a utility. Gated on the real GPU path (EGL surfaceless, `radeonsi`/Renoir, Mesa 24.3): renderer suite 83 passed / 1 skipped, `ruff check` clean, mypy clean on renderer and shared, `lint-arwaky-cli scan .` 0 violations. | @raka | None | 2026-09-16 |
| RENDER-05 | § Non-functional Requirements | `_PATH_PIXEL_CACHE` and the surface manager's `_pixel_cache` are count-bounded but byte-unbounded (merged-plan X-M1) | P1 | Done | Both are now bounded by entries *and* bytes. `_PATH_PIXEL_CACHE` and `utility_texture_registry.store_texture` share one ceiling at `f0e9241`; `CapabilitiesSurfaceManager._pixel_cache` — the last count-only store in the pipeline, capped at `TEXTURE_STORE_LIMIT` = 512 entries with no byte limit — took the same `TEXTURE_STORE_MAX_BYTES` (128 MiB) at `9307e05` through `lru_store_bounded` + `raster_bytes`, so no owner of decoded RGBA declares its own second number for the same payload. The gc census behind `COMP-06` had found `_PATH_PIXEL_CACHE` held 0 entries when a surface manager is bound, so that half is defensive; the surface-manager half is the GPU backend's real resolution boundary (`utility_gpu_rasterizer.py:194`) and was measured over 250 fixture frames: peak RSS 817.6 MiB holding all 213 decoded planes → 527.3 MiB holding 19, at 331.1 → 329.0 ms/frame, so the ceiling costs nothing on this working set. The `CPU` census (`measure300`, which resolves through `resolve_layer_pixels` and cannot see the surface cache) is unchanged by this slice, which is why the before/after pair above drives the manager directly. 2 new tests are RED on the pre-change file (2 failed / 7 passed) and GREEN after (9 passed). Gated on an isolated HEAD+2-file tree: renderer 91 passed / 1 skipped on EGL surfaceless, mypy clean (10 files), `ruff check` clean, `lint-arwaky-cli scan` 0 violations, full CPU workspace suite 784 passed / 3 skipped. | @raka | RENDER-04 | 2026-09-16 |
| RENDER-06 | § Non-functional Requirements | AES404 exception in `utility_gpu_rasterizer.py` — process-global EGL/GL state accepted and annotated. The linter does not detect module-level mutable globals; revisit when the AES spec adds a runtime-adapter layer or the GPU path is extracted into a separate process. | P2 | Done | Annotated at module level with a `# AES404-exception:` comment block (T5, PR #126, merged `7bc29fa`). Closed as a documented exception — no code restructuring this cycle. | @raka | None | 2026-09-18 |
| RENDER-07 | § Security | `nosec` is not in the AES304 bypass-pattern list; future `nosec` suppressions are invisible to `lint-arwaky-cli`. Track adding `nosec` to the pattern list. | P3 | Done | The three `# nosec B603` call-site comments in `utility_video_encoder.py` are scoped with invariant comments; the import-level `# nosec B404` is kept on the import line (T6, PR #127, merged `f1689d2`). The pattern-list gap is a tooling issue tracked in root BACKLOG; the renderer module's own `nosec` usage is fully scoped and documented. | @raka | None | 2026-09-18 |

## Scenario evidence

Each [FRD Test Scenario](FRD.md#test-scenarios) mapped to the test that carries it. `Kind`:
Automated — a named test asserts the scenario; Proxy — a named test asserts a stand-in
measurement for the scenario's claim; Manual — a human must check it; Gap — nothing asserts it.
`Last verified` pins the commit whose tree ran green:
`PSD_RASTER_BACKEND=cpu pytest modules/renderer -q` → 95 passed, 3 skipped (the 3 are the GPU
thread-affinity regressions, gated to the nightly job).

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| GPU-unavailable environments resolve to the CPU software rasterizer automatically | Automated | `tests/contract_renderer_wiring.py`, `tests/unit_renderer_lifecycle.py` | `test_cpu_backend_override_skips_gpu_probe`, `test_backend_fallback_is_logged`, `test_gpu_probe_degrades_to_cpu_when_pipeline_raises_attribute_error` | `0af2cd2` |
| The framebuffer clears transparent `(0, 0, 0, 0)` and preserves alpha on overlay planes | Automated | `tests/unit_renderer_frame_rasterizer.py`, `tests/unit_renderer_surface_bomb_degrades.py` | `test_scene_renderer_composites_independent_depth_layers`, `test_decompression_bomb_degrades_to_blank_and_is_not_cached` | `0af2cd2` |
| Design-only clipping never clips base, UI, canvas, cursor, or brush planes | Automated + Manual | `tests/unit_renderer_frame_rasterizer.py` | `test_design_only_clipping_never_clips_non_design_planes` — X-T3: design planes arrive pre-masked to the mockup silhouette via the Compositor (`CapabilitiesDesignMockup.generate_design_mockup`); non-design planes (mockup/canvas) keep their source pixels unclipped, asserted pixel-for-pixel. The pixel-appearance half of visual QA stays Manual |
| GL resource release is deterministic on the live EGL/PyOpenGL path when a render fails | Proxy | `tests/unit_renderer_lifecycle.py`, `tests/regression_renderer_egl_thread_affinity.py` | `test_rasterize_releases_backend_when_render_fails` and `test_failure_path_releases_every_resource_and_keeps_original_error` hold the release-on-failure order against a stub backend; the live-EGL half, `test_orchestrator_catches_broad_exception_via_clean_failed`, skips under `PSD_RASTER_BACKEND=cpu` and runs only on the nightly GPU job | `0af2cd2` |
| FFmpeg receives raw frames in monotonically increasing order and finalizes exactly once | Proxy | `tests/integration_renderer_stream_memory.py`, `tests/unit_renderer_encoder_robustness.py`, `modules/compositor/tests/unit_compositor_frame_stream.py` | `test_streaming_two_thousand_frames_keeps_memory_flat` feeds 2000 frames in order through the real encoder; `test_save_then_idle_cancel_preserves_completed_video` holds the finalize-once promise; `test_iter_frames_yields_monotonic_scene_frames` pins the ordering upstream | `0af2cd2` |
| Encoder cancellation kills the subprocess and removes the partial output file | Automated | `tests/unit_renderer_encoder_robustness.py`, `tests/unit_renderer_lifecycle.py` | `test_live_cancel_removes_partial_output`, `test_cancel_kills_and_waits_for_ffmpeg_process`, `test_cancel_during_run_is_not_swallowed_by_reservation_reset` | `0af2cd2` |
| Identical input streams produce identical MP4 outputs across runs | Automated | `tests/integration_renderer_determinism.py` | `test_rendering_one_fixture_twice_produces_identical_mp4` — one fixture rendered twice through the real compositor → renderer path into separate run folders, SHA-256 compared, gated on `PSD_RASTER_BACKEND=cpu` | `0af2cd2` |
| Memory stays flat across a multi-thousand-frame streaming render | Automated | `tests/integration_renderer_stream_memory.py` | `test_streaming_two_thousand_frames_keeps_memory_flat` — 2000 frames streamed into the real encoder, `ru_maxrss` sampled every 250 frames, growth capped at 64 MB and measured at 1.4 MB in 0.6 s | `0af2cd2` |

The two automated rows that close `RENDER-02` and `RENDER-03` measure the encoder and rasterizer
together. Neither covers the GPU texture cache, which is the remaining place a long render could
grow: `benches/` reports throughput only and the GPU regressions skip on CI.

## Blockers

None.

## Dependencies

None — `RENDER-01`..`RENDER-03` closed together in the scenario-evidence pass; the nightly GPU job
(`b357cc5`) is what the skipped thread-affinity regressions depend on.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 95 passed + 3 skipped at `0af2cd2` under `PSD_RASTER_BACKEND=cpu`; the 3 skips are the GPU-path regressions, which the nightly job (`b357cc5`) runs on llvmpipe and fails on skip. The single bench (`benches/bench_frame_rasterizer.py`) is out of the gate since root `WS-07` (`7950553`). |
| Type gate | Done | `mypy --config-file mypy-renderer.ini modules/renderer/src` now runs in the `ci.yml` Lint job as of root `WS-03`/`WS-04` closure at `c418256`. |
| Scenario evidence | Done | All 8 FRD Test Scenarios carry named tests in [Scenario evidence](#scenario-evidence), re-run green at `0af2cd2`. Two rows are honest about their limits: design-only clipping is a renderer Gap held up only by compositor geometry, and live-EGL release runs only on the nightly. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

| ID | Item | Priority | Notes |
|---|---|---|---|
| RENDER-08 | GPU-side GL texture residency over a long render is unmeasured. Host-side caches are byte-bounded (RENDER-05); VRAM residency requires a real-GPU runner (owner-side `X-G2`). Scope the Performance NFR to the CPU backend until `X-G2` lands. | P3 | Scenario evidence row 8 (memory flatness) carries CPU-path evidence only (`ru_maxrss` over 2000 frames). |
| RENDER-09 | The live-EGL release-determinism scenario is a Proxy and runs only on the nightly GPU job (skips under `PSD_RASTER_BACKEND=cpu`). The FRD scenario line carries the "(nightly GPU job)" qualifier. No action this cycle. | P3 | `tests/regression_renderer_egl_thread_affinity.py` — skip markers at `:52` and `:78`. |
| RENDER-10 | `_PATH_PIXEL_CACHE` in the shared taxonomy held 0 entries when a surface manager is bound (gc census behind COMP-06). The module-level path cache is defensive-only on the certified route. Remove when a gc census confirms it is never populated on any production path. | P3 | Owner: shared taxonomy (cross-module). |
| RENDER-11 | `CapabilitiesVideoEncoder` creates and destroys an `asyncio.AbstractEventLoop` per recording session. The pattern works under the one-video contract; if the encoder is ever reused concurrently, migrate to a long-lived loop or `asyncio.run`. No action this cycle. | P3 | Documented in the class docstring. |
| RENDER-12 | `_on_encoder_progress` in the orchestrator accepts `info: object` with runtime `isinstance` checks; a `TypedDict` or protocol for the encoder progress dict in shared taxonomy would give mypy a compile-time contract. P3, no action this cycle. | P3 | Low priority — runtime checks are correct. |
| RENDER-13 | GPU pipeline optimization: (A) VAAPI encode via FFmpeg — `h264_vaapi`/`hevc_vaapi` auto-detected when `/dev/dri/renderD128` exists, offloading H.264/HEVC encode to the dGPU; (B) batched motion-blur raster — one `render_batch` call processes N sub-samples in a single GL context instead of N × `render_frame`, cutting command overhead and keeping the shader pipeline filled; (C) async double-buffered PBO readback — a 4-slot PBO ring in `utility_gpu_rasterizer.render_batch` overlaps GPU render of sample N+1 with CPU readback of sample N, so the GPU never waits on the CPU; (D) full dGPU end-to-end — all three combined, 441-frame e2e render+encode on the RX 6800 XT: baseline 28.1 s → 4.5 s (6.3×); 5-sample motion-blur group 65.1 ms/frame-group → 44.5 ms (1.5×). `hevc_vaapi` added to `FASTSTART_CODECS`. VAAPI probe fix: the old `nullsrc=s=64x64` probe could not feed a VAAPI encoder (RGB → nv12 conversion fails); now probes with `testsrc=320x240` + `-vf format=nv12,hwupload` + `-vaapi_device`. | P0 | `unit_renderer_lifecycle.py` 12 passed, `unit_renderer_encoder_robustness.py` green, renderer suite 107 passed / 1 skipped; `ruff check` clean, mypy clean (renderer 12 files + 96 files), `lint-arwaky-cli scan modules/renderer` 0 violations. GPU numbers measured on `PSD_TL_EGL_RENDER_NODE=/dev/dri/renderD128` (RX 6800 XT, confirmed `GL_RENDERER` in each run). | @raka | RENDER-06 | 2026-09-20 |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Unified surface caches hardened after PR #61 review (`ba8a4f1`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 77 tests re-run green at `b8a624d`; cpu collect 74 passed + 3 skipped in 15.35s (`WS-09`); pipeline test timed 13.28s / 13.91s | @raka |
| 2026-09-15 | Health recorded as At Risk: three open scenario-evidence gaps incl. determinism | @raka |
| 2026-09-15 | Determinism and stream-memory tests added and 8 scenarios mapped (`fa19c37`); RENDER-01..RENDER-03 closed, Health back to On Track | @raka |
| 2026-09-15 | `test_system_pipeline_renders_fixture_psd_to_mp4` pins the 1.0 s background-only intro hold and the absence of reveal keyframes (`9f4385a`) | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done rows | @raka |
| 2026-09-16 | Merged-plan `X-T3` investigated, not closed: measured that the renderer has no clip stage and that `SceneFrame.clip_bounds`/`SceneLayer.clip_bounds` are written but read by no production code (byte-identical CPU frames with the clip unset, tight and wide). Design-only clipping is compositor-side silhouette masking. The scenario stays a Gap pending a spec decision on whether FR-004 is corrected or the rasterizer gains a clip stage | @raka |
| 2026-09-16 | `X-T3` closed on the owner's decision (correct the spec, delete the dead fields). FR-003's description and business rules no longer credit the rasterizer with clipping; `CompositedSceneVO.clip_bounds` and `SceneFrame.clip_bounds` are deleted along with their five constructor sites, and compositor FRD FR-005's `SceneFrame` output drops the clip-bounds term. Two errors in the row above are corrected here: the fields were on `CompositedSceneVO`/`SceneFrame`, not `SceneLayer`, and the spec clause was FR-003, not FR-004. Scenario Kind moves Gap → Proxy + Manual, held by the compositor silhouette test. Gates: 724 passed + 3 skipped, benches 32 passed, `ruff check` clean, scan 0 findings, mypy 1.19.1 clean on compositor and shared | @raka |
| 2026-09-17 | `X-T3` follow-up: added `test_design_only_clipping_never_clips_non_design_planes` to `tests/unit_renderer_frame_rasterizer.py` — a per-plane pixel assertion that design planes arrive pre-masked to the mockup silhouette while mockup/canvas planes keep their source pixels unclipped. Scenario Kind moves Proxy + Manual → Automated + Manual; the RENDER-01 count is now 6 Automated, 2 Proxy, 0 Gap | @raka |
| 2026-09-16 | Merged-plan `X-A4` rasterizer split landed at `38efc93` (856 → 567 + `taxonomy_renderer_egl_vo.py` 317 + `taxonomy_renderer_gl_vo.py` 123, `__all__` unchanged); opened `RENDER-04`/`RENDER-05`. Gated on this host's real GPU path (EGL surfaceless on radeonsi/Renoir, Mesa 24.3): renderer 83 passed / 1 skipped, scan 0 violations | @raka |
| 2026-09-16 | Merged-plan `X-M1` closed in this module: `9307e05` gave `CapabilitiesSurfaceManager._pixel_cache` the shared 128 MiB byte ceiling (`_PATH_PIXEL_CACHE` and the texture store were bounded at `f0e9241`), measured over 250 frames through the manager as 817.6 MiB holding 213 planes → 527.3 MiB holding 19 at 331.1 → 329.0 ms/frame; `RENDER-05` Done | @raka |
| 2026-09-18 | `RENDER-08`..`RENDER-12` recorded as deferred known limitations | @raka |
| 2026-09-18 | `RENDER-06` opened: AES404 exception annotated in `utility_gpu_rasterizer.py`; no code restructuring | @raka |
| 2026-09-18 | `RENDER-07` opened: scoped `# nosec` comments with invariant notes; kept blanket B404 import suppression while adding call-site B603 suppressions | @raka |
| 2026-09-18 | QA verification sweep at `0af2cd2`: 95 passed + 3 skipped (`PSD_RASTER_BACKEND=cpu`), `ruff check` clean, `ruff format --check` clean, mypy clean (11 files), `lint-arwaky-cli scan` 0 violations. All `Last verified` rows re-pointed from `fa19c37` to `0af2cd2` | @raka |
| 2026-09-18 | `RENDER-06` closed as documented exception (AES404 annotation in place, no restructuring this cycle); `RENDER-07` closed — renderer `nosec` usage fully scoped with invariant comments. Both open items resolved; header state moved to `Done`. | @raka |
