# BACKLOG — Scripting

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-13

## Progress Overview

FR-SCRIPTING-001..FR-SCRIPTING-004 ported from `modules/scripting` into `crates/scripting` (`psd-scripting`, L1 rule member) on `craft-psd`.

- **`root_scripting_container.rs`**: provided in `crates/scripting/src/root_scripting_container.rs` (matching `modules/scripting/src/root_scripting_container.py`) to satisfy the live `lint-arwaky-cli` AES702 check on every feature crate. Custom wiring remains available via `build_scripting_orchestrator(...)` and `ScriptingOrchestrator::new(...)`.
- **Known AES404 gap (documented)**: `utility_scripting_geometry.rs` remains in-crate under `crates/scripting/src/`, matching the existing Python tree's feature-local `utility_*` files. Moving feature-local utilities into `crates/shared` is deferred and tracked workspace-wide.
- **Top-level group alpha compositing (deferred)**: `CapabilitiesPsdAdapter::effective_node_rect` prefers visible non-empty group descendants (falling back to all non-empty descendants), while `extract_layer_alpha` returns `None` for `LayerNode::Group` (axis-aligned union bounds, `oriented_angle = 0.0`). Tracked here if top-level group fixtures are introduced.

In Progress (2026-12-25): Scripting crate trim (`scripting-trim`) — ~1,100 lines removed across 8 refactoring tasks (unified PSD reader, timeline pairing & z-order sort fix, typed `MotionAxis` + `ZLayer`, single-entry PSD cache, single orchestrate path, direct `&[LayerVO]` manifest generation, reduced `ScriptingOperationVO` to `ValidatePsd` + `Orchestrate`) with manifest byte-parity preserved. Blocked: None.

## Backlog Status

### FR-SCRIPTING-001: Read and validate one PSD

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesPsdAdapter` on `craft-psd` with per-instance `(path, mtime)` cache, group bounding-box union, `MAX_LAYER_RASTER_PIXELS` raster budget guard, 2x2 covariance PCA orientation, and fixture parity tests against `fixtures/{empty,corrupt,fixture-simple,fixture-complex}.psd`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SCRIPTING-002: Extract and classify layers

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesLayerClassifier` with deterministic FX, background (including single-layer PSD), semantic side, aspect-ratio/diagonal, and direction alternation rules. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SCRIPTING-003: Calculate sequential timing

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesTimelineCalculator` (`build_timeline`) with intro beat, intro zoom, per-layer reveal + clip-mask hold, shot-transition hold, outro hold, background-only `INTRO_DURATION` floor, and `round()` frame conversion. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SCRIPTING-004: Write a manifest

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesManifestWriter`, `ScriptingManifest`, and `LayerManifest` with JSON schema parity against Python `ScriptingManifest` output and XDG default/directory/explicit path resolution. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
