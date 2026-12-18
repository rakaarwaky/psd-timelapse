# FRD — Animator

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Animator crate (`psd-animator`, L2 composition root) is the animation stage of the sequential PSD-to-MP4 pipeline. It reads the `ScriptingManifest` produced by `psd-scripting` (L1), converts layer reveal windows into deterministic keyframe tracks, and writes the `AnimatorManifestVO` JSON file that `psd-compositor` consumes.

The crate generates motion keyframes, brush keyframes, and drag keyframes for each layer using PSD-native geometry. The `silk_ease` and `natural_arc` curves are exposed as crate-level functions so downstream capability crates can import them directly.

`AnimatorOrchestrator` is the single production agent entrypoint. `AnimatorContainer` wires `AnimatorCapability`, `BrushPathAnimator`, `DragPathAnimator`, and `ManifestWriter` into `AnimatorOrchestrator` for default composition (intended for the L3 `system` orchestrator once ported to Rust), while L3 composition roots may inject custom protocols via `build_animator_orchestrator(...)`.

```text
ScriptingManifest → AnimatorOrchestrator::execute()
                 → read → calculate → write → AnimatorManifestVO JSON
```

## Functional Requirements

### FR-ANIMATOR-001: Read and parse a scripting manifest

**Description:** The crate shall read a `ScriptingManifest` JSON file, validate its schema, and expose the typed layer metadata required to calculate keyframes.

#### Business Logic

- A missing or malformed manifest must stop the pipeline with `AnimatorManifestError` (read-stage errors carry a `read: ` prefix).
- The schema parser checks each scalar and layer field explicitly rather than delegating to `serde_json::from_value::<ScriptingManifest>` so missing/wrong-typed field errors match Python `AnimatorManifestError` messages 1:1.
- The crate shall not silently substitute a different manifest.

#### Edge Cases

- Missing input file.
- Malformed JSON (truncated, wrong type for a field).
- `layers` key absent or not a list.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IManifestWriterProtocol` |
| Method | `read_scripting_manifest` |
| Input | File path to a `ScriptingManifest` JSON. |
| Output | Typed `ScriptingManifest` struct. |
| Error | Return `AnimatorManifestError` with a descriptive message on missing or malformed input. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-001 | Read valid and malformed scripting manifests | Valid manifest deserializes; malformed manifest raises `AnimatorManifestError` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Schema validation coverage | 100% of required fields verified on fixtures |

### FR-ANIMATOR-002: Generate brush reveal keyframes

**Description:** For layers with `animation_type = "brush"`, the crate shall generate motion + brush keyframe pairs, sweeping along the longest layer axis with `silk_ease` progress and a perpendicular stroke wobble (AN-17). A lead-in frame is emitted when the reveal starts past frame 0.

#### Business Logic

- The sweep axis is horizontal when `width >= height`, vertical otherwise.
- Wobble amplitude is `max(width, height) * BRUSH_WOBBLE_RATIO`.
- Brush pressure is monotonic from 0 to 1 over the reveal window.
- Non-finite or zero-dimension bounds produce `BrushPathError`.

#### Edge Cases

- Non-finite bound values (NaN, inf).
- Zero-dimension bounds (`width <= 0` or `height <= 0`).
- Reveal window starting at frame 0 (no lead-in frame emitted).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IAnimateBrushProtocol` |
| Method | `generate_brush_path` |
| Input | Layer bounds and reveal window. |
| Output | Motion keyframes and brush keyframes for one layer. |
| Error | Return `BrushPathError` on non-finite or zero-dimension bounds. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-002 | Generate brush paths for valid, non-finite, and zero-dimension bounds | Valid path produces monotonic motion; invalid bounds produce `BrushPathError` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe parity | 100% match on `fixtures/*.psd` brush layers |

### FR-ANIMATOR-003: Generate drag reveal keyframes

**Description:** For layers with `animation_type = "drag"`, the crate shall generate motion + drag keyframe pairs, starting from a source edge and traveling to layer bounds with a minimum-jerk quintic travel and one-lobe sine overshoot settlement. A lead-in frame is emitted when the reveal starts past frame 0.

#### Business Logic

- `source_direction` is validated via `SourceDirectionVO::try_new` during timeline calculation and fails fast with `TrajectoryGenerationError` on unknown direction strings (matching Python `__post_init__`).
- Arc strength is `min(PATH_MARGIN / 2, distance * DRAG_ARC_DISTANCE_RATIO)` for left/right sources.
- Off-screen margin is `max(DRAG_OFFSCREEN_MIN_DISTANCE, bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR, bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR)`.
- Invalid bounds fall back to a sanitized linear path.

#### Edge Cases

- Non-finite bound values (falls back to sanitized linear path).
- Reveal window starting at frame 0 (no lead-in frame emitted).
- `center` source direction (linear path, no arc).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDragPathGeneratorProtocol` |
| Method | `generate_drag_path` |
| Input | Source direction, target bounds, and reveal window. |
| Output | Motion keyframes and drag keyframes for one layer. |
| Error | None (invalid bounds use sanitized linear fallback). |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-003 | Generate drag paths for all 9 source directions with valid and invalid bounds | Valid paths are smooth; invalid bounds fall back to linear |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe parity | 100% match on `fixtures/*.psd` drag layers |

### FR-ANIMATOR-004: Write the animator manifest

**Description:** The crate shall serialize the `AnimatorManifestVO` to JSON (2-space indent, matching Python `AnimatorManifestVO.to_json()`) and write it to the resolved output path.

#### Business Logic

- Output path resolution: explicit file path → write there; directory path → `animator-manifest-{psd_stem}.json` inside it; no path → XDG directory or timestamp-based file name.
- Parent directories are created as needed.

#### Edge Cases

- Output path is a directory (file name is appended).
- Output path is an explicit file (written directly).
- No output path and no PSD path (timestamp-based file name).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IManifestWriterProtocol` |
| Method | `create_animator_manifest` |
| Input | Animator manifest, optional output path, optional PSD path, optional timestamp. |
| Output | File path to the written JSON file. |
| Error | Return `AnimatorManifestError` on serialization or write failure. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-004 | Write manifests to directory, explicit file, and XDG default paths | All three paths produce valid JSON; schema matches Python output |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Manifest JSON parity | 100% schema and value parity on `fixtures/*.psd` |

### FR-ANIMATOR-005: Expose path easing curves

**Description:** The crate shall expose deterministic path easing functions as crate-level public APIs so downstream capability crates can import them directly. These curves model the natural silk-thread reveal easing and the asymmetric arc deflection used by brush and drag paths.

#### Business Logic

- The silk easing maps linear progress through a cubic bezier curve clamped to `[0.0, 1.0]`.
- The natural arc function computes asymmetric deflection amplitude along flight progress.

#### Edge Cases

- Progress outside `[0.0, 1.0]` (clamped).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IAnimateBrushProtocol` |
| Method | `silk_ease` |
| Input | Linear progress value in `[0.0, 1.0]`. |
| Output | Eased progress value in `[0.0, 1.0]`. |
| Error | None |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-005 | Evaluate easing at 0.0, 0.5, and 1.0 | Returns approximately 0.0, 0.8004, and 1.0 respectively |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Easing parity | Within 1e-3 of Python reference values |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `AnimatorOrchestrator` |
| Aggregate | `AnimatorAggregate` |
| Method | `execute` |
| Request | `AnimatorRequestVO` |
| Response | `AnimatorResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
