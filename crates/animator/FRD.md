# FRD — Animator

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Animator feature reads a `ScriptingManifest` produced by the scripting crate, calculates deterministic per-layer keyframes and a camera track, and writes the resulting manifest files consumed by the compositor. One orchestrator agent entrypoint (`AnimatorOrchestrator::execute`) drives the pipeline; per-stage behavior is split across five capability domains, each owned by one protocol:

```text
ScriptingManifest JSON
        │
        ▼
IManifestWriterProtocol (read + sidecar writes)
        │
        ▼
IAnimatorProtocol (per-layer keyframe dispatch: brush | drag | none)
        │
        ├── IAnimateBrushProtocol      (brush reveal paths + brush-manifest build)
        ├── IDragPathGeneratorProtocol (drag reveal paths + drag-manifest build)
        └── ICameraProjectionProtocol (camera track build + per-frame sampling)
        │
        ▼
camera-manifest.json + brush-manifest.json + drag-manifest.json
```

The orchestrator delegates read and write verbs to the manifest writer capability, and read-calculate-write orchestration to the runner capability, which in turn delegates each per-layer stage to the brush, drag, and camera capabilities. The crate also exposes the deterministic path easing curves (silk easing, natural arc, cubic bezier axis) as crate-level functions for internal use and direct import by downstream crates.

## Functional Requirements

### FR-ANIMATOR-001: Orchestrate the animator pipeline

**Description:** The crate shall provide a single runner capability that dispatches the read → calculate → write pipeline over a scripting manifest: it generates per-layer motion, brush, and drag keyframes from PSD-native geometry, assembles the full animator manifest in memory, and writes the camera, brush, and drag manifest files in order.

#### Business Logic

- Per-layer dispatch: layers with `animation_type = "brush"` produce motion + brush keyframes; `"drag"` produces motion + drag keyframes; `"none"` produces no keyframes. Any other value stops the pipeline with an `AnimatorDomainError` naming the layer.
- Each layer's reveal window is derived from its visible range and clip duration; a clamped reveal range emits a clip warning but does not fail the run.
- A progress callback, when provided, reports `(done, total, layer_id)` before each layer is processed.
- The camera track is built by the injected camera projection capability; its failure stops the pipeline.
- The brush and drag manifest builds are owned by their respective path capabilities; empty builds (no participating layers) are tolerated at calculate time and reported as `None` (nothing to write) by the writer.
- The written camera manifest path is the pipeline result; an empty brush or drag build skips that sidecar (`Ok(None)`), while real serialization or IO failures propagate and fail the orchestration.
- The PSD path used for output naming falls back to the scripting manifest's `psd_path` when not explicitly provided.

#### Edge Cases

- Unsupported `animation_type` value → `AnimatorDomainError` identifying the layer.
- Clip duration shorter than the visible span → reveal range clamped, warning emitted.
- No brush or drag layers present → sidecar manifests are skipped (`Ok(None)`); camera manifest is still the authoritative output.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IAnimatorProtocol` |
| Method | `read_scripting_manifest`, `calculate_timeline`, `orchestrate` |
| Input | Scripting manifest file path; optional output path, PSD path, and progress callback. |
| Output | In-memory `AnimatorManifestVO` (calculate) or the written camera manifest file path (orchestrate). |
| Error | `AnimatorDomainError` (unsupported animation type, camera build failure, or delegated read/write failure). |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Manifest with brush, drag, and static layers | Run orchestration | Per-layer keyframes match the path-domain outputs; camera manifest is written and its path returned |
| Manifest with an unsupported animation type | Calculate the timeline | `AnimatorDomainError` names the offending layer |
| Manifest with no brush or drag layers | Run orchestration | Camera manifest is written; no brush or drag sidecar file is produced |
| Identical input manifests | Calculate the timeline twice | Both animator manifests are equivalent |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Pipeline determinism | 100% for equal inputs |
| Stage delegation | 100% of per-stage verbs executed through the injected protocols |

### FR-ANIMATOR-002: Generate brush reveal keyframes

**Description:** For layers with `animation_type = "brush"`, the crate shall generate motion + brush keyframe pairs, sweeping along the longest layer axis with silk-ease progress along a straight center line. The same capability owns the end-to-end brush-manifest payload build: which layers participate and the per-layer entry shape of `brush-manifest.json`.

#### Business Logic

- The sweep axis is horizontal when `width >= height`, vertical otherwise. The brush starts and ends outside opposite edges on the layer's center line. The clearance is 20% of the sweep length, or 67% of the perpendicular dimension if the ring needs more room.
- The reveal duration is clamped to a minimum frame span so short reveals still resolve.
- Brush diameter is proportional to the cross-axis dimension. The stroke stays straight and the diameter is constant during a reveal.
- A lead-in frame holds the layer at rest one frame before the reveal starts when the reveal starts past frame 0.
- The brush manifest includes only brush layers with motion keyframes under `brush_layers`. Each entry carries the full motion track, layer identity, sweep axis, and brush diameter in PSD pixels. Position is interpolated linearly between samples.

#### Edge Cases

- Non-finite bound values (NaN, inf) → `BrushPathError`.
- Zero or negative dimension bounds → `BrushPathError`.
- Reveal window starting at frame 0 → no lead-in frame emitted.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IAnimateBrushProtocol` |
| Method | `generate_brush_path`, `build_brush_manifest` |
| Input | Layer bounds and reveal frame range (path); per-layer keyframes map (manifest build). |
| Output | Motion keyframes + brush keyframes for one layer; brush-manifest build payload (or empty when no layer carries motion keyframes). |
| Error | `BrushPathError` on non-finite or zero-dimension bounds. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Valid wide layer bounds | Generate a brush path | Motion sweeps the horizontal axis with monotonic eased progress; wobble is zero at both endpoints |
| Valid tall layer bounds | Generate a brush path | Motion sweeps the vertical axis |
| Non-finite or zero-dimension bounds | Generate a brush path | `BrushPathError` is raised |
| No layer carries motion keyframes | Build the brush manifest | The build is empty; the writer treats it as nothing to write (`Ok(None)`) |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe parity | 100% match on `fixtures/*.psd` brush layers |
| Path determinism | 100% for equal inputs |

### FR-ANIMATOR-003: Generate drag reveal keyframes

**Description:** For layers with `animation_type = "drag"`, the crate shall generate motion + drag keyframe pairs, starting from an off-screen source edge and traveling to the layer bounds with a minimum-jerk travel and a one-lobe overshoot settlement. The same capability owns the end-to-end drag-manifest payload build: which layers participate and the per-layer entry shape of `drag-manifest.json`.

#### Business Logic

- The off-screen start point is placed at a margin of `max(DRAG_OFFSCREEN_MIN_DISTANCE, width * DRAG_OFFSCREEN_SCALE_FACTOR, height * DRAG_OFFSCREEN_SCALE_FACTOR)` beyond the layer center along the chosen source edge.
- Top, bottom, and center sources travel a straight line; left and right sources additionally deflect along the natural-arc curve with strength `min(PATH_MARGIN / 2, distance * DRAG_ARC_DISTANCE_RATIO)`.
- Travel follows a minimum-jerk quintic; the final settle portion rides one positive sine lobe that starts and ends exactly at the destination.
- A lead-in frame holds the layer at its off-screen source point one frame before the drag starts when the reveal starts past frame 0.
- Invalid bounds are sanitized to finite, minimum-dimension coordinates and the path degrades to the linear form — no error is raised.
- The drag manifest includes only drag layers with drag keyframes under `drag_layers`. Each entry carries the full drag track including intermediate easing, the arc, and the final settle.

#### Edge Cases

- Non-finite bound values → sanitized linear path.
- Zero-dimension bounds → sanitized minimum-dimension linear path.
- Reveal window starting at frame 0 → no lead-in frame emitted.
- `center` source direction → linear path, no arc deflection.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDragPathGeneratorProtocol` |
| Method | `generate_drag_path`, `build_drag_manifest` |
| Input | Source direction, target bounds, and reveal frame range (path); per-layer keyframes map (manifest build). |
| Output | Motion keyframes + drag keyframes for one layer; drag-manifest build payload (or empty when no layer carries drag keyframes). |
| Error | None (invalid bounds fall back to the sanitized linear path). |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Each of the 9 source directions with valid bounds | Generate drag paths | Left/right paths carry arc deflection; all paths end exactly at the layer center |
| Non-finite or zero-dimension bounds | Generate a drag path | A finite linear path is produced; no error is raised |
| No layer carries drag keyframes | Build the drag manifest | The build is empty; the writer treats it as nothing to write (`Ok(None)`) |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe parity | 100% match on `fixtures/*.psd` drag layers |
| Path determinism | 100% for equal inputs |

### FR-ANIMATOR-004: Project camera motion

**Description:** The crate shall own the complete camera-manifest computation: scene-to-output framing, sparse target-frame sampling of per-frame camera state, camera timeline derivation, and the authoritative 3D-layer whitelist. Per-frame sampling is also exposed for downstream consumers that need a camera transform for an arbitrary frame.

#### Business Logic

- Scene size and origin use the PSD canvas when its dimensions are valid. Otherwise, the scene uses the bounding box of layer bounds, or a 1×1 scene at the origin when no layers exist.
- Framing fits the PSD canvas into the 1080×1920 composition using the same centered scale as the compositor. Zoom is clamped to `[CAMERA_ZOOM_MIN, CAMERA_ZOOM_MAX]`.
- Camera keyframes are sampled at timeline boundaries and at every rendered brush or drag motion key. The camera follows the same piecewise-linear path sent to the compositor.
- Frames before the first animated layer blend from the stationary camera into the intro zoom; animated frames track the active layer. Cross-layer blends use the available hold, and the outro starts after the final clip and configured hold. For a drag, the camera approaches from its current framing and meets the layer 20% of the path from the destination, then follows it the rest of the way.
- Brush and drag targets interpolate between the same positions and frame times emitted in their sidecar manifests. The start time is clamped to the layer’s first visible frame.
- The 3D-layer whitelist includes every manifest layer plus a brush-reveal capsule shape (`BrushReveal_{layer_id}`) for each brush layer that carries motion — the single authoritative source for 3D enablement.
- Equal inputs produce byte-for-byte equivalent serialized camera builds.

#### Edge Cases

- No layers in the scripting manifest → 1×1 scene at the origin; framing remains well-defined.
- No animated layers → canonical stationary camera track.
- Layer without its own motion keyframes → the layer's own manifest geometry is used as the tracking target.
- Frame index before the first animated start → intro blend from the stationary camera.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICameraProjectionProtocol` |
| Method | `build_camera_manifest`, `compute_frame_camera_transform` |
| Input | Scripting manifest + per-layer keyframes (build); layer metadata, layer pixel maps, animator keyframes, frame index, framing config, and optional pre-built timeline (single-frame sampling). |
| Output | Camera manifest build (framing config, camera transform keyframes, populated camera timeline, 3D-layer whitelist); a single `CameraTransformKeyframe` for one frame. |
| Error | Animator domain error when the camera payload cannot be assembled. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Animated target layer with valid motion | Build the camera manifest | Follow keys track the target deterministically and keyframes sample the sparse target frames only |
| No animated layers | Build the camera manifest | A canonical stationary camera track is emitted |
| The 3D whitelist request | Build the camera manifest | Every manifest layer and every brush layer's `BrushReveal_{layer_id}` shape appear exactly once |
| Equal manifests and inputs | Build the camera manifest twice | Both builds are byte-for-byte equivalent after serialization |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Camera build determinism | 100% for equal inputs |
| Keyframe frame accuracy | < 1 frame offset from the sparse target set |

### FR-ANIMATOR-005: Read and write manifest files

**Description:** The crate shall read `ScriptingManifest` JSON files with strict schema validation and write the animator output manifests — the camera manifest, and the brush and drag sidecar manifests — to disk in pretty-printed JSON with deterministic paths.

#### Business Logic

- The scripting manifest read validates the root object and every field: `total_frames` (u64), `fps` and `duration_seconds` (numeric), optional `psd_path`, a `layers` array of fully typed layer entries, and an optional `canvas` object.
- Each layer entry requires `bounds` (x, y, width, height), a two-element `visible_range` of u64, `id`, `name`, `sequence_folder`, `animation_type`, `motion`, `source_direction`, `duration`, and `clip_duration`; `blend_mode` defaults to `"normal"` and `mask_texture_path` is optional.
- The camera manifest serializes `camera_keyframes` in a fixed field order (`frame`, `camera_timeline` phase label, `position`) plus the `three_d_layers` whitelist; each entry carries only the null object position (x/y/z). The serialized z is the negation of the computed camera distance. A keyframe whose timeline is absent carries no phase label.
- The brush and drag sidecar manifests serialize the pre-built entry payloads under `brush_layers` / `drag_layers` root keys.
- Output path resolution: an explicit file path renames the `animator-manifest` stem to the sidecar stem; a directory path appends `{stem}-{psd_stem}.json` (timestamp when no PSD stem is known); no path falls back to the XDG per-run manifest directory or the shared manifest directory with a timestamped file name.
- Parent directories are created as needed before each write.
- The camera manifest write is authoritative: it errors when the manifest carries no camera keyframes. Brush and drag writes return no path (`Ok(None)`) and write no file when the corresponding build is empty; real serialization or IO failures are errors.

#### Edge Cases

- Missing input file → `AnimatorManifestError`.
- Malformed JSON or non-object root → `AnimatorManifestError` with a descriptive message.
- Missing or mistyped required field → `AnimatorManifestError` naming the field.
- `visible_range` with length other than two → `AnimatorManifestError`.
- Camera manifest requested for a manifest without camera keyframes → `AnimatorManifestError`.
- No output path and no PSD path → timestamp-based file name in the shared manifest directory.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IManifestWriterProtocol` |
| Method | `read_scripting_manifest`, `create_camera_manifest`, `create_brush_manifest`, `create_drag_manifest` |
| Input | File path to a `ScriptingManifest` JSON (read); an in-memory animator manifest, optional output path, optional PSD path, and optional run timestamp (writes). |
| Output | Typed `ScriptingManifest` struct (read); the written camera manifest file path, and `Some` path or `None` for the optional brush/drag sidecars (writes). |
| Error | `AnimatorManifestError` (via the animator domain error) on missing or malformed input, an empty camera build, serialization failure, or write failure. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Valid scripting manifest file | Read the manifest | The typed manifest deserializes with all required layer fields |
| Malformed scripting manifest (truncated JSON, wrong field type, missing `layers`) | Read the manifest | `AnimatorManifestError` with a message naming the failing field |
| Manifest with camera keyframes | Write the camera manifest | A valid `camera-manifest.json` is written with phase-labeled keyframes and the 3D whitelist |
| Manifest without camera keyframes | Write the camera manifest | `AnimatorManifestError` is raised |
| Empty brush or drag build | Write the sidecar manifest | No path is returned (`None`) and no file is written |
| Writes to a directory, an explicit file, and no path | Write any manifest | All three resolve to valid JSON files at the documented path shapes |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Schema validation coverage | 100% of required fields verified on fixtures |
| Manifest JSON parity | 100% schema and value parity on `fixtures/*.psd` |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `AnimatorOrchestrator` |
| Aggregate | `AnimatorAggregate` |
| Method | `execute` |
| Request | `AnimatorRequestVO` |
| Response | `AnimatorResponseVO` containing the typed scripting manifest, the in-memory animator manifest, or the written manifest path |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
