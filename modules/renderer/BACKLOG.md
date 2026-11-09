# BACKLOG — Renderer

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-09-18

## Progress Overview

Done: FR-RENDERER-001..FR-RENDERER-004 shipped and green — `PSD_RASTER_BACKEND=cpu
pytest modules/renderer -q` → 95 passed + 3 skipped at `0af2cd2` (2026-09-18). All FRD
Test Scenarios carry named tests in Scenario evidence and
re-run green.

## Backlog Status

### FR-RENDERER-001: Render context and driver capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `contract_renderer_wiring.py`, `unit_renderer_gpu_pipeline_state.py` and the thread-affinity regressions `regression_renderer_egl_thread_affinity.py` / `regression_renderer_gpu_rasterizer_thread.py` green inside the 77-test run at `b8a624d`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-RENDERER-002: Texture and surface manager capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_renderer_surface_cache.py`, `unit_renderer_gpu_texture_lru.py` and `unit_renderer_dedup_raster_key.py` green; the unified surface caches were hardened after the PR #61 review as `ba8a4f1` (2026-09-15). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-RENDERER-003: Frame rasterizer capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_renderer_frame_rasterizer.py` asserts golden pixel values and `regression_renderer_pipeline_size_invariant.py` pins the invariant, both inside the 77-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-RENDERER-004: Video encoder capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_renderer_encoder_robustness.py` and `unit_renderer_lifecycle.py` green inside the 77-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-RENDERER-005: Rasterizer clipping (corrected)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | FR-RENDERER-003's description and business rules no longer credit the rasterizer with clipping; `CompositedSceneVO.clip_bounds` and `SceneFrame.clip_bounds` are deleted along with their five constructor sites, and compositor FRD FR-RENDERER-005's `SceneFrame` output drops the clip-bounds term. Design-only clipping is compositor-side silhouette masking, held by the compositor silhouette test (`test_design_only_clipping_never_clips_non_design_planes` in `tests/unit_renderer_frame_rasterizer.py`). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
