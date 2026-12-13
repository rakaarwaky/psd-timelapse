# BACKLOG — Scripting

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-12-13

## Progress Overview

FR-SCRIPTING-001..FR-SCRIPTING-004 ported from `modules/scripting` into `crates/scripting` (`psd-scripting`, L1 rule member) on `craft-psd`.

- **No `root_scripting_container.rs`**: as an L1 rule member (Group 7 / AES702), `crates/scripting` omits the composition root container (Python's `root_scripting_container.py` was a documented AES702 deviation). Construction is exposed through `ScriptingCapability::new(...)` and `ScriptingOrchestrator::new(psd_input, capability)` for L2/L3 composition roots.
- **Known AES404 gap (documented)**: `utility_scripting_geometry.rs` and `utility_scripting_classification.rs` remain in-crate under `crates/scripting/src/`, matching the existing Python tree's 23 feature-local `utility_*` files. Moving feature-local utilities into `crates/shared` is deferred and tracked workspace-wide.

In Progress: None. Blocked: None.

## Backlog Status

### FR-SCRIPTING-001: Read and validate one PSD

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesCraftPsdAdapter` on `craft-psd` with per-instance `(path, mtime)` cache, group bounding-box union, `MAX_LAYER_RASTER_PIXELS` raster budget guard, 2x2 covariance PCA orientation, and fixture parity tests against `fixtures/{empty,corrupt,fx-hoodie,sycan-front-shirt,sycan-pants}.psd`. |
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
| Done | Ported `CapabilitiesTimelineCalculator` and `ScriptingCapability::generate_timeline` with intro beat, intro zoom, per-layer reveal + clip-mask hold, shot-transition hold, outro hold, background-only `INTRO_DURATION` floor, and `round()` frame conversion. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SCRIPTING-004: Write a manifest

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesScriptingManifestWriter`, `ScriptingManifest`, and `LayerManifest` with JSON schema parity against Python `ScriptingManifest` output and XDG default/directory/explicit path resolution. |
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
