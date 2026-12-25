# FRD — Scripting

## Feature Overview

The Scripting crate (`psd-scripting`) is the planning stage of the sequential PSD-to-MP4 pipeline. It reads one PSD via `craft-psd`, validates the document, maps the top-level layer structure into domain objects, classifies each layer, computes timing, and writes the scripting manifest consumed by Animator. The crate does not render pixels, animate frames, encode video, or expose an external network/CLI API. Its output is the single source of truth for layer identity, z-order, bounds, visibility, animation type, source direction, and visible frame range.

```text
PSD file → ScriptingOrchestrator::execute()
          → validate → parse → classify → sequential timeline → manifest
```

`ScriptingOrchestrator` is the only production agent entrypoint. `ScriptingContainer` wires `CapabilitiesPsdAdapter`, `CapabilitiesLayerClassifier`, `CapabilitiesTimelineCalculator`, and `CapabilitiesManifestWriter` into `ScriptingOrchestrator`.

## Functional Requirements

### FR-SCRIPTING-001: PSD Adapter

**Description:** The crate shall accept one `.psd` input path, reject missing or unsupported files, and expose document dimensions, layer count, layer names, visibility, bounds, and top-level ordering derived from the PSD file's layer stack order.

#### Business Logic

- A corrupt document or layer without usable bounds shall stop the pipeline.
- The crate shall not silently substitute a different fixture or input.
- Top-level layer ordering is derived from the PSD file's layer stack order (bottom-to-top).

#### Edge Cases

- Missing input file.
- Unsupported file extension (`.psb`, `.pdd`).
- Empty PSD (zero layers).
- Invalid layer bounds.

#### Technical Specification


| Aspect   | Detail                                                                                                                                                                                                     |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Protocol | `IPsdInputProtocol`                                                                                                                                                                                        |
| Method   | `validate_psd`, `get_psd_info`, `load_psd_for_input`                                                                                                                                                       |
| Input    | `.psd` file path.                                                                                                                                                                                          |
| Output   | Document dimensions, layer count, layer names, visibility, bounds, and top-level ordering.                                                                                                                 |
| Error    | Return `ScriptingError::FileNotFound` for missing input, `ScriptingError::PsdValidation` for unsupported extensions/empty documents/invalid bounds, and `ScriptingError::PsdParse` for corrupt PSD inputs. |
| Event    | None                                                                                                                                                                                                       |


#### Test


| Context          | When Action                        | Then Observable Result                                                                                                                                                              |
| ---------------- | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FR-SCRIPTING-001 | Read and validate `fixtures/*.psd` | Dimensions, layer counts, and manifest fields match the frozen golden baseline in the scripting acceptance tests (`crates/scripting/tests/`); negative paths are covered separately |


#### Metric


| Target Metric             | Value                                                                                                                                                                                                                     |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Layer tree + RGBA8 parity | 100% match with the frozen golden baseline (expected manifest field values and schema) in the scripting acceptance tests (`crates/scripting/tests/`), originally produced by the removed Python reference implementation. |


### FR-SCRIPTING-002: Layer Classifier

**Description:** The crate shall preserve the PSD bottom-to-top order and classify each layer to produce supported reveal styles (`none`, `brush`, or `drag`).

#### Business Logic

- The PSD eye-toggle is authoritative for a layer's visibility.
- The background layer (`none`) shall remain visible for the whole render; "visible throughout" describes the timeline behavior of a *visible* background layer, not of a hidden one.
- The lowest top-level layer is the background, and a background never animates: a document with a single top-level layer is that layer alone, classified `BACKGROUND` with reveal `none`, never a drag or brush candidate.
- FX layers (`[FX]...`) are static (`none`) regardless of z-order.
- Artwork classification and source direction must be deterministic.

#### Edge Cases

- Empty layers.
- Layers without bounds.
- Unrecognized layer names.
- A one-layer document (the lone layer is the background, so the document carries no reveal).

#### Technical Specification


| Aspect   | Detail                                                                               |
| -------- | ------------------------------------------------------------------------------------ |
| Protocol | `ILayerClassifierProtocol`                                                           |
| Method   | `classify_layers`                                                                    |
| Input    | PSD top-level layers, geometry, and semantic layer names.                            |
| Output   | Ordered list of top-level PSD layers with their animation type and source direction. |
| Error    | None — degenerate geometry falls back to deterministic defaults; the Result signature of ILayerClassifierProtocol is reserved for custom protocol implementations that may surface ScriptingError::LayerClassification. |
| Event    | None                                                                                 |


#### Test


| Context          | When Action                                                  | Then Observable Result                                        |
| ---------------- | ------------------------------------------------------------ | ------------------------------------------------------------- |
| FR-SCRIPTING-002 | Classify single-layer, FX, directional, and elongated layers | Deterministic reveal style, motion axis, and source direction |


#### Metric


| Target Metric         | Value                                                                                                                                                                                                                                                         |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Classification parity | 100% match with the frozen golden baseline (expected manifest field values and schema) in the scripting acceptance tests (`crates/scripting/tests/`), originally produced by the removed Python reference implementation; coverage limited to asserted cases. |


### FR-SCRIPTING-003: Timeline Calculator

**Description:** The crate shall calculate each animated layer's start frame and duration. The timeline opens with a two-part intro on the base layer: a still beat of `INTRO_DURATION` (= 0.2 s) followed by a zoom-in glide of `INTRO_ZOOM_DURATION` (= 1.0 s); the first animated reveal starts at `t = INTRO_DURATION + INTRO_ZOOM_DURATION`. Each animated reveal is followed by a clip-mask hold of `CLIP_MASK_DURATION_SECONDS` (= 0.5 s); the timeline advances by `duration + clip_duration` per animated layer, and static (`none`) layers remain visible for the full timeline window. When another animated layer follows, a shot-transition hold of `HOLD_AFTER_REVEAL_SECONDS` (= 1.0 s, configurable via `TimelineConfigVO.hold_after_reveal`) is inserted after the clip-mask hold. After the final reveal, the timeline closes with `OUTRO_DURATION` (= 2.0 s). Second-to-frame conversion rounds to the nearest frame (`round`), never truncates. A document with no reveal at all starts at `t = 0` and lasts `INTRO_DURATION`.

#### Business Logic

- The approved P0 durations are `DRAG = 3.0s`, `BRUSH = 2.5s`, and `NONE = 0.0s` for reveal duration; the manifest `duration` field of a static layer is its full visibility window.
- Static (`none`) layers remain visible for the full timeline window.
- The timeline advances by `duration + clip_duration` per animated layer.
- Second-to-frame conversion rounds to the nearest frame, never truncates.

#### Edge Cases

- Layers without animations (all-static document).
- A document whose layers are all static, which starts at `t = 0` and holds for `INTRO_DURATION`.

#### Technical Specification


| Aspect   | Detail                                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------- |
| Protocol | `ITimelineCalculatorProtocol`                                                                                          |
| Method   | `build_timeline`                                                                                                       |
| Input    | Ordered layers, their classifications, and an optional `TimelineConfigVO`.                                             |
| Output   | Start frame, duration, clip duration, and visible range.                                                               |
| Error    | Return `ScriptingError::TimelineCalculation` if timing cannot be calculated or the layer/classification counts differ. |
| Event    | None                                                                                                                   |


#### Test


| Context          | When Action                                                   | Then Observable Result                                        |
| ---------------- | ------------------------------------------------------------- | ------------------------------------------------------------- |
| FR-SCRIPTING-003 | Generate timelines for animated and background-only documents | Exact start times, hold spacing, and rounded frame boundaries |


#### Metric


| Target Metric         | Value                                                                                                                                                                                                                      |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Frame-boundary parity | Exact match with the frozen golden baseline (expected manifest field values and schema) in the scripting acceptance tests (`crates/scripting/tests/`), originally produced by the removed Python reference implementation. |


### FR-SCRIPTING-004: Manifest Writer

**Description:** The manifest writer shall persist valid JSON containing the PSD information and calculated layer metadata. A layer is rendered at a frame only when both `visible` (the initial PSD eye state) and `visible_range` (the layer's action window) are true for that frame.

#### Business Logic

- The manifest shall contain enough information for downstream stages to answer which layers are visible at a frame without re-reading PSD semantics.
- A layer is rendered at a frame only when both `visible` and `visible_range` are true for that frame.
- Manifest write failure propagates to the caller.

#### Edge Cases

- File permission issues.
- Directory output path vs explicit file path vs XDG default path.

#### Technical Specification


| Aspect   | Detail                                                                                                                                       |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Protocol | `IManifestWriterProtocol`                                                                                                                    |
| Method   | `create_scripting_manifest`                                                                                                                  |
| Input    | PSD path, frame rate, total frames, layer metadata, animation type, source direction, visible range, and timing.                             |
| Output   | JSON manifest file matching the schema asserted by the frozen golden baseline in the scripting acceptance tests (`crates/scripting/tests/`). |
| Error    | Return `ScriptingError::ScriptingManifest` on serialization or write failure.                                                                |
| Event    | None                                                                                                                                         |


#### Test


| Context          | When Action                                        | Then Observable Result                                                                                                               |
| ---------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| FR-SCRIPTING-004 | Serialize and write manifests for `fixtures/*.psd` | JSON schema and asserted field values match the frozen golden baseline in the scripting acceptance tests (`crates/scripting/tests/`) |


#### Metric


| Target Metric        | Value                                                                                                                                                                                                                                       |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Manifest JSON parity | 100% schema and value parity with the frozen golden baseline (expected manifest field values and schema) in the scripting acceptance tests (`crates/scripting/tests/`), originally produced by the removed Python reference implementation. |


## Public Interface


| Aspect    | Detail                  |
| --------- | ----------------------- |
| Agent     | `ScriptingOrchestrator` |
| Aggregate | `ScriptingAggregate`    |
| Method    | `execute`               |
| Request   | `ScriptingRequestVO`    |
| Response  | `ScriptingResponseVO`   |


## Reference


| Artifact        | Purpose                                           | Link                                     |
| --------------- | ------------------------------------------------- | ---------------------------------------- |
| PRD.md          | Business goals, user stories, and scope           | [PRD.md](../../PRD.md)                   |
| ROADMAP.md      | Timeline, phasing, and dependencies               | [ROADMAP.md](../../ROADMAP.md)           |
| BACKLOG.md      | Task tracking, epics, and implementation status   | [BACKLOG.md](BACKLOG.md)                 |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
