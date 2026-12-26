# BACKLOG — Animator

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-16

## Progress Overview

All five animator capability domains are implemented in `crates/animator` (`psd-animator`, L2 composition root); the entrypoint is `AnimatorOrchestrator` over `AnimatorAggregate::execute`, with per-stage verbs dispatched through the five capability protocols named in the FRD.

- `AnimatorCapability` (the `IAnimatorProtocol` runner) wires the pipeline: per-layer keyframe dispatch, camera build delegation, and read→calculate→write orchestration with the camera manifest as the authoritative output.
- The brush and drag path capabilities own both their keyframe generation and their end-to-end manifest builds (`brush-manifest.json` / `drag-manifest.json` payload shaping); the writer serializes the pre-built payloads.
- The camera capability owns the complete camera-manifest computation (framing, sparse keyframe sampling, `CameraTimeline` phases, 3D-layer whitelist); the compositor consumes the resulting track.
- `silk_ease`, `natural_arc`, and `cubic_bezier_axis` are crate-level `pub fn`s re-exported from `lib.rs` so the compositor and debug crates import the shared curves directly.
- Known AES404 gap (documented): the four `utility_animator_*` files remain in-crate under `crates/animator/src/`; moving feature-local utilities into `crates/shared` is deferred and tracked workspace-wide.

In Progress: None. Blocked: None.

## Backlog Status

### FR-ANIMATOR-001: Orchestrate the animator pipeline

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `AnimatorCapability` implements `IAnimatorProtocol` (`read_scripting_manifest`, `calculate_timeline`, `orchestrate`): per-layer brush/drag/none dispatch with clip-clamp warnings, progress callback, camera build delegation, and camera-authoritative orchestration with tolerant sidecar writes. Verified at `f8c284c9` with `cargo test -p psd-animator`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

### FR-ANIMATOR-002: Generate brush reveal keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `BrushPathAnimator` implements `IAnimateBrushProtocol` (`generate_brush_path`, `build_brush_manifest`): longest-axis sweep, silk-ease progress, AN-17 perpendicular wobble with size pulse, lead-in frame, `BrushPathError` on non-finite/zero-dimension bounds, and the `brush_layers` payload build. Verified at `f8c284c9` with `cargo test -p psd-animator`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

### FR-ANIMATOR-003: Generate drag reveal keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `DragPathAnimator` implements `IDragPathGeneratorProtocol` (`generate_drag_path`, `build_drag_manifest`): all 9 source directions, natural-arc deflection for left/right, minimum-jerk quintic travel with one-lobe overshoot settle, lead-in frame, sanitized linear fallback for invalid bounds, and the `drag_layers` payload build. Verified at `f8c284c9` with `cargo test -p psd-animator`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

### FR-ANIMATOR-004: Project camera motion

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCameraProjection` implements `ICameraProjectionProtocol` (`build_camera_manifest`, `compute_frame_camera_transform`): scene-bounds framing on the canonical 1920×1080 output, sparse target-frame sampling, intro/hold/track/transition/outro camera state math, populated `CameraTimeline`, and the authoritative 3D-layer whitelist. Verified at `f8c284c9` with `cargo test -p psd-animator`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-16 |

### FR-ANIMATOR-005: Read and write manifest files

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `ManifestWriter` implements `IManifestWriterProtocol` (`read_scripting_manifest`, `create_camera_manifest`, `create_brush_manifest`, `create_drag_manifest`): strict scripting-manifest schema validation with `AnimatorManifestError`, phase-labeled `camera-manifest.json` with the 3D whitelist, pre-built brush/drag sidecar serialization, and file/directory/XDG path resolution. Verified at `f8c284c9` with `cargo test -p psd-animator`. |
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
