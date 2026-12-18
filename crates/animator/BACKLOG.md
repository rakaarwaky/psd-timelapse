# BACKLOG — Animator

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-13

## Progress Overview

FR-ANIMATOR-001..FR-ANIMATOR-005 ported from `modules/animator` into `crates/animator` (`psd-animator`, L2 composition root) on `craft-ease`.

- **`root_animator_container.rs`**: provided in `crates/animator/src/root_animator_container.rs` (matching `modules/animator/src/root_animator_container.py`) to satisfy the live `lint-arwaky-cli` AES702 check on every feature crate. Custom wiring remains available via `build_animator_orchestrator(...)`, `AnimatorCapability::new(...)`, and `AnimatorOrchestrator::new(...)`.
- **Known AES404 gap (documented)**: six `utility_*` files remain in-crate under `crates/animator/src/` (`utility_animator_bg_fade.rs`, `utility_animator_clip_warning.rs`, `utility_animator_lead_in.rs`, `utility_animator_silk_easing.rs`, `utility_animator_timeline.rs`, `utility_motion_quality.rs`), matching the existing Python tree's feature-local `utility_*` files. Moving feature-local utilities into `crates/shared` is deferred and tracked workspace-wide.
- **BG_FADE_ENABLED = false** (production default): background fade keyframes are off by default; see `taxonomy_animator_constant.rs`.

In Progress: None. Blocked: None.

## Backlog Status

### FR-ANIMATOR-001: Read and parse a scripting manifest

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `ManifestWriter` with `read_scripting_manifest` schema validation and `AnimatorManifestError` for missing/malformed input. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-ANIMATOR-002: Generate brush reveal keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `BrushPathAnimator` with longest-axis sweep, `silk_ease` progress, AN-17 stroke wobble, lead-in frame, and `BrushPathError` for invalid bounds. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-ANIMATOR-003: Generate drag reveal keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `DragPathAnimator` with all 9 source directions, arced/linear paths, minimum-jerk quintic travel, sine-lobe overshoot settlement, and sanitized fallback for invalid bounds. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-ANIMATOR-004: Write the animator manifest

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `ManifestWriter::create_animator_manifest` with XDG / directory / explicit path resolution and 2-space-indent JSON matching Python `AnimatorManifestVO.to_json()`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-ANIMATOR-005: Expose silk_ease and natural_arc

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `silk_ease` and `natural_arc` exposed as crate-level `pub fn`s in `utility_animator_silk_easing.rs`, re-exported from `lib.rs`. `silk_ease` uses `craft_ease::Easing::cubic_bezier` with a bisection fallback matching Python exactly. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

### FR-ANIMATOR-006: Build shared canvas mapping

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCanvasMapping` implements `ICanvasMappingProtocol`; `CanvasMapping`, `CanvasRect`, `ScreenSpaceTransform`, `CameraFramingConfig` VOs owned by animator. Deterministic PSD-native-to-output-canvas coordinate conversion for layer, brush, cursor, and camera. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

### FR-ANIMATOR-007: Project camera motion

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCameraProjection` implements `ICameraProjectionProtocol`; `CameraState`, `CameraKeyframe`, `CameraMotion`, `CameraTimeline` VOs owned by animator. `utility_animator_camera_projection.rs` provides stateless projection helpers. Animator manifest now emits `canvas_mapping`, `camera_keyframes`, `camera_motion`, `camera_framing_config`. Runner builds mapping and computes per-frame camera state/motion. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
