# FRD — Scripting

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Reference

- [Project PRD](../../PRD.md)
- [Animator FRD](../animator/FRD.md)
- [Shared FRD](../shared/FRD.md)
- [System FRD](../system/FRD.md)
- [Backlog](BACKLOG.md)

## System Overview

The Scripting module is the planning stage of the sequential PSD-to-MP4 pipeline. It reads one PSD, validates the document, maps the top-level layer structure into domain objects, classifies each layer, computes timing, and writes the scripting manifest consumed by Animator.

The module does not render pixels, animate frames, encode video, or expose a public API. Its output is the single source of truth for layer identity, z-order, bounds, visibility, animation type, source direction, and visible frame range.

```text
PSD file → ScriptingOrchestrator.orchestrate()
          → validate → parse → classify → sequential timeline → manifest
```

`ScriptingOrchestrator` is the only production agent entrypoint. `CapabilitiesPsdToolsAdapter`, `CapabilitiesLayerClassifier`, `CapabilitiesTimelineCalculator`, and `CapabilitiesScriptingManifestWriter` are the only capabilities in its root wiring. Legacy timeline planning, world loading, image extraction, and PSD validator surfaces are not part of this module.

## Functional Requirements

### FR-SCRIPTING-001: Read and validate one PSD

- **Description**: The module shall accept one `.psd` input path, reject missing or unsupported files, and expose document dimensions, layer count, layer names, visibility, bounds, and top-level ordering derived from the PSD file's layer stack order.
- **Input**: `.psd` file path.
- **Output**: Document dimensions, layer count, layer names, visibility, bounds, and top-level ordering.
- **Business Rules**: A corrupt document or layer without usable bounds shall stop the pipeline. The module shall not silently substitute a different fixture or input.
- **Edge Cases**: Missing input, unsupported extension, empty PSD, invalid layer bounds.
- **Error Handling**: Raise a file-not-found error, reject with accepted extensions, stop with validation error, stop with layer-specific validation error.

### FR-SCRIPTING-002: Extract and Classify layers

- **Description**: The module shall preserve the PSD bottom-to-top order and classify each layer to produce supported reveal styles (`NONE`, `BRUSH`, or `DRAG`).
- **Input**: PSD top-level layers, geometry, and semantic layer names.
- **Output**: Ordered list of top-level PSD layers with their animation type and source direction.
- **Business Rules**: The PSD eye-toggle is authoritative for a layer's visibility. The background layer (`NONE`) shall remain visible for the whole render; "visible throughout" describes the timeline behavior of a *visible* background layer, not of a hidden one. The lowest top-level layer is the background, and a background never animates: a document with a single top-level layer is that layer alone, classified `BACKGROUND` with reveal `NONE`, never a drag or brush candidate. Animated layers shall use sequential, non-overlapping visible ranges. Artwork classification and source direction must be deterministic.
- **Edge Cases**: Empty layers, layers without bounds, unrecognized names, a one-layer document (the lone layer is the background, so the document carries no reveal).
- **Error Handling**: Stop with validation error or fallback to deterministic defaults.

### FR-SCRIPTING-003: Calculate sequential timing

- **Description**: The module shall calculate each animated layer's start frame and duration.
- **Input**: Animation type.
- **Output**: Start frame, duration, and visible range.
- **Business Rules**: The approved P0 durations are `DRAG = 3.0s`, `BRUSH = 2.5s`, and `NONE = 0.0s` is the *reveal* duration of a static layer; the manifest `duration` field of a static layer is its *visibility window* — the full timeline, not a reveal. The timeline opens with a two-part intro on the base layer: a still beat of `INTRO_DURATION` (= 0.2s) where the camera holds the neutral full-product framing without moving, then a zoom-in glide of `INTRO_ZOOM_DURATION` (= 1.0s) during which the compositor camera eases from that overview into the first shot's framing; the first animated reveal starts at t = INTRO_DURATION + INTRO_ZOOM_DURATION. Each animated reveal is followed by a clip-mask hold of `CLIP_MASK_DURATION_SECONDS` (= 0.5s); the timeline advances by `duration + clip_duration` per animated layer, and static (`NONE`) layers remain visible for the full timeline window. When another animated layer follows, a shot-transition hold of `HOLD_AFTER_REVEAL_SECONDS` (= 1.0s, configurable via `TimelineConfigVO.hold_after_reveal`) is inserted after the clip-mask hold so the finished design stays on screen — the compositor camera parks on it and only pans to the next shot during the hold's final frames; the last reveal runs straight into the end-of-video zoom-out, and `0.0` restores the contiguous pre-hold sequencing. After that final zoom-out the timeline closes with a still outro hold of `OUTRO_DURATION` (= 2.0s): the camera and the finished frame stay frozen so viewers have time to take the result in. Second-to-frame conversion rounds to the nearest frame (`round`), never truncates, because accumulated float error (e.g. `8.2 * 30 == 245.999...`) must not shift a shot boundary down a frame. A document with no reveal at all (the background-only case FR-002 names) begins its actions at t=0 and lasts `INTRO_DURATION`, so downstream stages receive a positive frame count instead of an empty manifest. The timeline shall process one video sequentially and shall not create batch jobs, parallel workers, schedulers, or distributed locks.
- **Edge Cases**: Layers without animations; a document whose layers are all static, which starts at t=0 and holds for the intro duration.
- **Error Handling**: Raise validation error if timing cannot be calculated.

### FR-SCRIPTING-004: Write a manifest

- **Description**: The manifest writer shall persist valid JSON containing the PSD information and calculated layer metadata.
- **Input**: PSD path, canvas dimensions, frame rate, total frames, layer metadata, animation type, source direction, visible range, and timing.
- **Output**: JSON manifest file.
- **Business Rules**: The manifest shall contain enough information for downstream stages to answer which layers are visible at a frame without re-reading PSD semantics. A layer is rendered at a frame only when both `visible` (the initial PSD eye state) and `visible_range` (the layer's action window) are true for that frame.
- **Edge Cases**: File permission issues, disk full.
- **Error Handling**: Manifest write failure shall propagate to the controller.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `load_psd_for_input` | PSD file path (`PsdFilePathVO`) | List of `LayerVO`: `layer_id`, `name`, `bounds`, `z_layer`, `is_visible` | Reads PSD, maps top-level layer structure, preserves PSD bottom-to-top order |
| `classify_layer` | `LayerVO` | `ClassificationResult`: `category`, `reveal_style`, `motion`, `source_direction` | Determines deterministic animation style and source direction |
| `calculate_duration` | `RevealStyleVO` | `Duration` | Calculates layer sequential reveal duration |
| `create_scripting_manifest` | `ScriptingManifest`, output file path, source PSD path (optional, for default naming) | Saved JSON file path; layer entries: `id`, `name`, `bounds`, `visible`, `animation_type`, `motion`, `source_direction`, `visible_range`, `duration`, `clip_duration`, `sequence_folder` | Persists valid JSON containing layer metadata and timing |

The table above lists capability operations only. The orchestrator aggregate operations below are the production entrypoints on `ScriptingOrchestrator` (`<corresponding module file>`):

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `parse_psd` | PSD file path (`PsdFilePathVO`), `TimelineConfigVO` (optional) | List of `LayerVO` | Reads ordered top-level layers from one PSD |
| `validate_psd` | PSD file path (`PsdFilePathVO`) | `PsdInfoVO` | Validates the input path and returns PSD metadata before planning; a zero-layer PSD raises |
| `classify_layers` | List of `LayerVO` | List of `LayerClassificationVO` | Classifies ordered layers and attaches deterministic semantic source directions |
| `generate_timeline` | List of `LayerVO`, `TimelineConfigVO` (optional) | `TimelineEntity` | Builds one sequential timeline from ordered layers |
| `generate_manifest` | `TimelineEntity`, layer bounds mapping, `ManifestPathVO` / PSD path / layer names / layer visibility (optional) | `ManifestPathVO` | Serializes one timeline manifest and returns its saved path |
| `orchestrate` | PSD file path (`PsdFilePathVO`), `TimelineConfigVO` and `ManifestPathVO` (optional) | `ManifestPathVO` | Runs parse, validation, classification, sequencing, and manifest write end to end |

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| {...} | {...} | {...} | {...} |

## Non-functional Requirements (Detailed)

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## Test Scenarios

Verification state for these scenarios lives in [BACKLOG.md](BACKLOG.md).

- A multi-layer PSD fixture yields top-level layers in PSD bottom-to-top order in the manifest.
- The bottom-most layer in the PSD becomes the first layer in the manifest sequence; each subsequent layer follows file order.
- The base layer can be classified as `NONE` and remains visible throughout the timeline.
- Animated layers have deterministic sequential, non-overlapping visible ranges.
- Manifest preserves names, bounds, visibility, z-order, animation type, direction, and timing.
- Re-running the same input produces the same classification and source directions.
- Invalid input and invalid bounds fail with actionable errors.
- `.psb` and `.pdd` inputs are rejected with a clear unsupported-extension message.

## Assumptions & Constraints

- Capability code shall remain side-effect free except for the explicit manifest writer.
- Layer names and bounds must survive serialization without lossy normalization; control characters and edge whitespace introduced by export tooling are sanitized once at the parse boundary.

## Glossary

- **NONE**: No animation.
- **BRUSH**: Reveal progressively.
- **DRAG**: Move into place.
