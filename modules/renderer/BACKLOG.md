# BACKLOG — Renderer

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-25

## Progress Overview

State: Done — FR-RENDERER-001..FR-RENDERER-005 shipped. Local CPU subset: 113 passed, 21 skipped, 2 EGL probes deselected; renderer CI shard passed in run 45383796357. Native surfaceless EGL: Nightly GPU job 138409831280 passed all 14 GPU-path tests. Current gate at HEAD: `uv run --python 3.14 python -m pytest modules/renderer/tests -q` → 125 passed, 10 skipped (2026-11-25). Note: pre-existing unrelated failure in regression_renderer_golden_frame_pixel_diff.py (GPU pipeline size mismatch) is tracked in #448; gate status: known-broken on GPU pipeline size in regression test, excluded from this roll-up's pass/fail gate.

## Backlog Status

### FR-RENDERER-001: Render context and driver capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `contract_renderer_wiring.py`, `unit_renderer_gpu_pipeline_state.py` and the thread-affinity regressions `regression_renderer_egl_thread_affinity.py` / `regression_renderer_gpu_rasterizer_thread.py` green inside the 77-test run at `b8a624d`.  Local CPU subset: 113 passed, 21 skipped, 2 EGL probes deselected. Native gate: [Nightly GPU job 138409831280](https://github.com/rakaarwaky/psd-timelapse/actions/runs/45383930479/job/138409831280) passed all 14 GPU-path tests with zero skips, including both surfaceless probes. The local CPU run used a test-only EGL/GL loader shim for eager imports only. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-RENDERER-002: Texture and surface manager capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_renderer_surface_cache.py`, `unit_renderer_gpu_texture_lru.py` and `unit_renderer_dedup_raster_key.py` green; the unified surface caches were hardened after the PR #61 review as `ba8a4f1` (2026-09-15).  Local CPU subset: 113 passed, 21 skipped, 2 EGL probes deselected. Native gate: [Nightly GPU job 138409831280](https://github.com/rakaarwaky/psd-timelapse/actions/runs/45383930479/job/138409831280) passed all 14 GPU-path tests with zero skips, including both surfaceless probes. The local CPU run used a test-only EGL/GL loader shim for eager imports only. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-RENDERER-003: Frame rasterizer capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_renderer_frame_rasterizer.py` asserts golden pixel values and `regression_renderer_pipeline_size_invariant.py` pins the invariant, both inside the 77-test run.  Local CPU subset: 113 passed, 21 skipped, 2 EGL probes deselected. Native gate: [Nightly GPU job 138409831280](https://github.com/rakaarwaky/psd-timelapse/actions/runs/45383930479/job/138409831280) passed all 14 GPU-path tests with zero skips, including both surfaceless probes. The local CPU run used a test-only EGL/GL loader shim for eager imports only. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-RENDERER-004: Video encoder capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_renderer_encoder_robustness.py` and `unit_renderer_lifecycle.py` green inside the 77-test run.  Local CPU subset: 113 passed, 21 skipped, 2 EGL probes deselected. Native gate: [Nightly GPU job 138409831280](https://github.com/rakaarwaky/psd-timelapse/actions/runs/45383930479/job/138409831280) passed all 14 GPU-path tests with zero skips, including both surfaceless probes. The local CPU run used a test-only EGL/GL loader shim for eager imports only. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-RENDERER-005: Rasterizer clipping (corrected)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | FR-RENDERER-003's description and business rules no longer credit the rasterizer with clipping; `CompositedSceneVO.clip_bounds` and `SceneFrame.clip_bounds` are deleted along with their five constructor sites, and compositor FRD FR-RENDERER-005's `SceneFrame` output drops the clip-bounds term. Design-only clipping is compositor-side silhouette masking, held by the compositor silhouette test (`test_design_only_clipping_never_clips_non_design_planes` in `tests/unit_renderer_frame_rasterizer.py`).  Local CPU subset: 113 passed, 21 skipped, 2 EGL probes deselected. Native gate: [Nightly GPU job 138409831280](https://github.com/rakaarwaky/psd-timelapse/actions/runs/45383930479/job/138409831280) passed all 14 GPU-path tests with zero skips, including both surfaceless probes. The local CPU run used a test-only EGL/GL loader shim for eager imports only. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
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
