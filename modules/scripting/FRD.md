# FRD — Scripting

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Scripting module is the planning stage of the sequential PSD-to-MP4 pipeline. It reads one PSD, validates the document, maps the top-level layer structure into domain objects, classifies each layer, computes timing, and writes the scripting manifest consumed by Animator.

The module does not render pixels, animate frames, encode video, or expose a public API. Its output is the single source of truth for layer identity, z-order, bounds, visibility, animation type, source direction, and visible frame range.

```text
PSD file → ScriptingOrchestrator.orchestrate()
          → validate → parse → classify → sequential timeline → manifest
```

`ScriptingOrchestrator` is the only production agent entrypoint. `CapabilitiesPsdToolsAdapter`, `CapabilitiesLayerClassifier`, `CapabilitiesTimelineCalculator`, and `CapabilitiesScriptingManifestWriter` are the only capabilities in its root wiring. Legacy timeline planning, world loading, image extraction, and PSD validator surfaces are not part of this module.

## Functional Requirements

### FR-SCRIPTING-001: Read and validate one PSD

**Description:** The module shall accept one `.psd` input path, reject missing or unsupported files, and expose document dimensions, layer count, layer names, visibility, bounds, and top-level ordering derived from the PSD file's layer stack order.

#### Business Logic

- A corrupt document or layer without usable bounds shall stop the pipeline.
- The module shall not silently substitute a different fixture or input.
- Top-level layer ordering is derived from the PSD file's layer stack order (bottom-to-top).

#### Edge Cases

- Missing input file.
- Unsupported file extension (`.psb`, `.pdd`).
- Empty PSD (zero layers).
- Invalid layer bounds.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The module shall accept one `.psd` input path, reject missing or unsupported files, and expose document dimensions, layer count, layer names, visibility, bounds, and top-level ordering derived from the PSD file's layer stack order. |
| Business Rules | A corrupt document or layer without usable bounds shall stop the pipeline. The module shall not silently substitute a different fixture or input. Top-level layer ordering is derived from the PSD file's layer stack order (bottom-to-top). |
| Edge Cases | Missing input file. Unsupported file extension (`.psb`, `.pdd`). Empty PSD (zero layers). Invalid layer bounds. |
| Capability | CapabilitiesPsdToolsAdapter |
| Protocol | `IPsdToolsAdapterProtocol` |
| Method | `load_psd_for_input` |
| Input | `.psd` file path. |
| Output | Document dimensions, layer count, layer names, visibility, bounds, and top-level ordering. |
| Error | Raise a file-not-found error for missing input, reject with accepted extensions for unsupported files, stop with a validation error for empty documents, stop with a layer-specific validation error for invalid bounds. |
| Event | None |
| Test | `load_psd_for_input` on valid multi-layer PSD returns dimensions, count, names, visibility, bounds, ordering; missing file raises file-not-found; `.psb` file raises unsupported-extension error; empty PSD raises validation error |
| Metric | Validation Error Rate 0% |

### FR-SCRIPTING-002: Extract and classify layers

**Description:** The module shall preserve the PSD bottom-to-top order and classify each layer to produce supported reveal styles (`NONE`, `BRUSH`, or `DRAG`).

#### Business Logic

- The PSD eye-toggle is authoritative for a layer's visibility.
- The background layer (`NONE`) shall remain visible for the whole render; "visible throughout" describes the timeline behavior of a *visible* background layer, not of a hidden one.
- The lowest top-level layer is the background, and a background never animates: a document with a single top-level layer is that layer alone, classified `BACKGROUND` with reveal `NONE`, never a drag or brush candidate.
- Animated layers shall use sequential, non-overlapping visible ranges.
- Artwork classification and source direction must be deterministic.

#### Edge Cases

- Empty layers.
- Layers without bounds.
- Unrecognized layer names.
- A one-layer document (the lone layer is the background, so the document carries no reveal).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The module shall preserve the PSD bottom-to-top order and classify each layer to produce supported reveal styles (`NONE`, `BRUSH`, or `DRAG`). |
| Business Rules | The PSD eye-toggle is authoritative for a layer's visibility. The background layer (`NONE`) shall remain visible for the whole render. The lowest top-level layer is the background; a document with a single top-level layer is classified `BACKGROUND` with reveal `NONE`. Animated layers shall use sequential, non-overlapping visible ranges. Artwork classification and source direction must be deterministic. |
| Edge Cases | Empty layers. Layers without bounds. Unrecognized layer names. A one-layer document carries no reveal. |
| Capability | CapabilitiesLayerClassifier |
| Protocol | `ILayerClassifierProtocol` |
| Method | `classify_layer` |
| Input | PSD top-level layers, geometry, and semantic layer names. |
| Output | Ordered list of top-level PSD layers with their animation type and source direction. |
| Error | Stop with a validation error or fallback to deterministic defaults. |
| Event | None |
| Test | `classify_layer` on multi-layer PSD gives deterministic classification with valid reveal style; one-layer PSD classified as `BACKGROUND` with reveal `NONE`; layer with no bounds returns validation error or deterministic default |
| Metric | Classification Determinism 100% |

### FR-SCRIPTING-003: Calculate sequential timing

**Description:** The module shall calculate each animated layer's start frame and duration. The timeline opens with a two-part intro on the base layer: a still beat of `INTRO_DURATION` (= 0.2 s) where the camera holds the neutral full-product framing without moving, then a zoom-in glide of `INTRO_ZOOM_DURATION` (= 1.0 s) during which the compositor camera eases from that overview into the first shot's framing; the first animated reveal starts at t = INTRO_DURATION + INTRO_ZOOM_DURATION. Each animated reveal is followed by a clip-mask hold of `CLIP_MASK_DURATION_SECONDS` (= 0.5 s); the timeline advances by `duration + clip_duration` per animated layer, and static (`NONE`) layers remain visible for the full timeline window. When another animated layer follows, a shot-transition hold of `HOLD_AFTER_REVEAL_SECONDS` (= 1.0 s, configurable via `TimelineConfigVO.hold_after_reveal`) is inserted after the clip-mask hold so the finished design stays on screen — the compositor camera parks on it and only pans to the next shot during the hold's final frames; the last reveal runs straight into the end-of-video zoom-out, and `0.0` restores the contiguous pre-hold sequencing. After that final zoom-out the timeline closes with a still outro hold of `OUTRO_DURATION` (= 2.0 s): the camera and the finished frame stay frozen so viewers have time to take the result in. Second-to-frame conversion rounds to the nearest frame (`round`), never truncates, because accumulated float error (e.g. `8.2 * 30 == 245.999...`) must not shift a shot boundary down a frame. A document with no reveal at all (the background-only case FR-SCRIPTING-002 names) begins its actions at t=0 and lasts `INTRO_DURATION`, so downstream stages receive a positive frame count instead of an empty manifest. The timeline shall process one video sequentially and shall not create batch jobs, parallel workers, schedulers, or distributed locks.

#### Business Logic

- The approved P0 durations are `DRAG = 3.0s`, `BRUSH = 2.5s`, and `NONE = 0.0s` is the *reveal* duration of a static layer; the manifest `duration` field of a static layer is its *visibility window* — the full timeline, not a reveal.
- Static (`NONE`) layers remain visible for the full timeline window.
- The timeline advances by `duration + clip_duration` per animated layer.
- Second-to-frame conversion rounds to the nearest frame, never truncates.
- The timeline processes one video sequentially; no batch jobs, parallel workers, schedulers, or distributed locks.

#### Edge Cases

- Layers without animations (all-static document).
- A document whose layers are all static, which starts at t=0 and holds for the intro duration.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The module shall calculate each animated layer's start frame and duration. The timeline opens with a two-part intro on the base layer: a still beat of `INTRO_DURATION` (= 0.2 s) where the camera holds the neutral full-product framing without moving, then a zoom-in glide of `INTRO_ZOOM_DURATION` (= 1.0 s); the first animated reveal starts at t = INTRO_DURATION + INTRO_ZOOM_DURATION. Each animated reveal is followed by a clip-mask hold of `CLIP_MASK_DURATION_SECONDS` (= 0.5 s); the timeline advances by `duration + clip_duration` per animated layer, and static (`NONE`) layers remain visible for the full timeline window. When another animated layer follows, a shot-transition hold of `HOLD_AFTER_REVEAL_SECONDS` (= 1.0 s) is inserted after the clip-mask hold; the last reveal runs straight into the end-of-video zoom-out, and `0.0` restores the contiguous pre-hold sequencing. After that final zoom-out the timeline closes with a still outro hold of `OUTRO_DURATION` (= 2.0 s). |
| Business Rules | The approved P0 durations are `DRAG = 3.0s`, `BRUSH = 2.5s`, and `NONE = 0.0s` is the reveal duration of a static layer; the manifest `duration` field of a static layer is its visibility window — the full timeline, not a reveal. Static (`NONE`) layers remain visible for the full timeline window. The timeline advances by `duration + clip_duration` per animated layer. Second-to-frame conversion rounds to the nearest frame, never truncates. The timeline processes one video sequentially; no batch jobs, parallel workers, schedulers, or distributed locks. |
| Edge Cases | Layers without animations (all-static document). A document whose layers are all static starts at t=0 and holds for the intro duration. |
| Capability | CapabilitiesTimelineCalculator |
| Protocol | `ITimelineCalculatorProtocol` |
| Method | `calculate_duration` |
| Input | Animation type. |
| Output | Start frame, duration, and visible range. |
| Error | Raise a validation error if timing cannot be calculated. |
| Event | None |
| Test | `calculate_duration` on DRAG layer returns start frame and 3.0 s duration; on BRUSH layer returns 2.5 s duration; on NONE layer returns full timeline visibility window; on all-static document starts at t=0 and lasts `INTRO_DURATION` |
| Metric | Timing Determinism 100% |

### FR-SCRIPTING-004: Write a manifest

**Description:** The manifest writer shall persist valid JSON containing the PSD information and calculated layer metadata. A layer is rendered at a frame only when both `visible` (the initial PSD eye state) and `visible_range` (the layer's action window) are true for that frame.

#### Business Logic

- The manifest shall contain enough information for downstream stages to answer which layers are visible at a frame without re-reading PSD semantics.
- A layer is rendered at a frame only when both `visible` and `visible_range` are true for that frame.
- Manifest write failure propagates to the controller.

#### Edge Cases

- File permission issues.
- Disk full.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The manifest writer shall persist valid JSON containing the PSD information and calculated layer metadata. A layer is rendered at a frame only when both `visible` (the initial PSD eye state) and `visible_range` (the layer's action window) are true for that frame. |
| Business Rules | The manifest shall contain enough information for downstream stages to answer which layers are visible at a frame without re-reading PSD semantics. A layer is rendered at a frame only when both `visible` and `visible_range` are true for that frame. Manifest write failure propagates to the controller. |
| Edge Cases | File permission issues. Disk full. |
| Capability | CapabilitiesScriptingManifestWriter |
| Protocol | `IScriptingManifestWriterProtocol` |
| Method | `create_scripting_manifest` |
| Input | PSD path, canvas dimensions, frame rate, total frames, layer metadata, animation type, source direction, visible range, and timing. |
| Output | JSON manifest file. |
| Error | Manifest write failure shall propagate to the controller. |
| Event | None |
| Test | `create_scripting_manifest` on valid timeline with layers writes valid JSON manifest file; unwritable output path raises `OSError` and leaves no partial file |
| Metric | Manifest Write Error Rate 0% |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `ScriptingOrchestrator` |
| Aggregate | `ScriptingAggregate` |
| Method | `execute` |
| Request | `ScriptingRequestVO` |
| Response | `ScriptingResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
