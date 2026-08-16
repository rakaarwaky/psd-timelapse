# FRD — Scripting Module

**Status:** P0 contract baseline; legacy pipeline cleanup complete

**Audience:** Engineers, QA, and technical leads implementing PSD analysis and manifest generation.

## 1. System Overview

The Scripting module is the planning stage of the sequential PSD-to-MP4 pipeline. It reads one PSD, validates the document, maps the top-level layer structure into domain objects, classifies each layer, computes timing, and writes the scripting manifest consumed by Animator.

The module does not render pixels, animate frames, encode video, or expose a public API. Its output is the single source of truth for layer identity, z-order, bounds, visibility, animation type, source direction, and visible frame range.

```text
PSD file → ScriptingOrchestrator.orchestrate()
          → parse → validate → classify → sequential timeline → manifest
```

`ScriptingOrchestrator` is the only production agent entrypoint. `AdapterPsdTools`, `LayerPipeline`, and `AdapterScriptingManifestWriter` are the only capabilities in its root wiring. Legacy timeline planning, world loading, image extraction, and PSD validator surfaces are not part of this module.

## 2. Functional Requirements

### FR-001: Read and validate one PSD

The module shall accept one `.psd`, `.psb`, or `.pdd` input path, reject missing or unsupported files, and expose document dimensions, layer count, layer names, visibility, bounds, and top-level ordering.

A corrupt document or layer without usable bounds shall stop the pipeline with an actionable error. The module shall not silently substitute a different fixture or input.

### FR-002: Preserve top-level layer order

The module shall preserve the PSD bottom-to-top order used by the compositor. For the SYCAN hoodie fixture the expected semantic order is:

| Pipeline index | Layer name | Role | Animation |
|---:|---|---|---|
| 0 | `mockup only hoodie` | Static background/base | `NONE` |
| 1 | `design center` | First artwork reveal | `BRUSH` or `DRAG` according to classification |
| 2 | `design right` | Second artwork reveal | `BRUSH` or `DRAG` according to classification |
| 3 | `design left` | Third artwork reveal | `BRUSH` or `DRAG` according to classification |

The background layer shall remain visible for the whole render. Animated layers shall use sequential, non-overlapping visible ranges and shall remain visible after their reveal has completed.

### FR-003: Classify layers

Classification shall produce one of the supported reveal styles: `NONE`, `BRUSH`, or `DRAG`. The background is `NONE`. Artwork classification may use geometry and semantic layer names, but the result must be deterministic for the same PSD.

Source direction must also be deterministic. The current semantic convention is center from below, right from the right, and left from the left. A source direction is metadata for Animator and Compositor; it is not permission to introduce a third fade animation.

### FR-004: Calculate sequential timing

The module shall calculate each animated layer's start frame and duration from the single `LayerPipeline.calculate_duration()` capability. The approved P0 durations are `DRAG = 3.0s`, `BRUSH = 2.5s`, and `NONE = 0.0s`; the capability returns the shared `Duration` value object and the orchestrator converts it only at the timeline serialization boundary. The timeline shall process one video sequentially and shall not create batch jobs, parallel workers, schedulers, or distributed locks.

The manifest shall contain enough information for downstream stages to answer which layers are visible at a frame without re-reading PSD semantics.

### FR-005: Write a manifest

The manifest writer shall persist valid JSON containing the PSD path, canvas dimensions, frame rate, total frames, layer metadata, animation type, source direction, visible range, and timing. Schema versioning is deferred until the manifest contract is explicitly versioned. A write failure shall propagate to the controller.

## 3. Data Contract

| Field | Required meaning |
|---|---|
| `layers` | Ordered list of top-level PSD layers |
| `name` | Stable human-readable layer name |
| `z_index` / order | Bottom-to-top compositing order |
| `bounds` | PSD-native layer bounds |
| `visible` | Source visibility state |
| `animation_type` | `NONE`, `BRUSH`, or `DRAG` |
| `source_direction` | Deterministic entry/reveal direction |
| `visible_range` | Sequential frame interval for first visibility |
| `duration` | Reveal duration in frames or seconds |

## 4. Error Handling

| Scenario | Required behavior |
|---|---|
| Missing input | Raise a file-not-found error before planning |
| Unsupported extension | Reject the input with the accepted extensions |
| Empty PSD | Stop with validation error |
| Invalid layer bounds | Stop with layer-specific validation error |
| Manifest write failure | Propagate the filesystem error to the controller |
| Cancellation before handoff | Stop before starting the next pipeline stage |

## 5. Non-functional Requirements

The module shall be deterministic for identical input and configuration. Capability code shall remain side-effect free except for the explicit manifest writer. Layer names and bounds must survive serialization without lossy normalization. The implementation must remain compatible with the repository's AES naming, import, and aggregate-wiring rules.

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | The hoodie fixture yields four top-level layers in the documented order |
| AC-002 | The mockup layer is `NONE` and remains visible throughout the timeline |
| AC-003 | Design center, right, and left have deterministic sequential ranges |
| AC-004 | Manifest preserves names, bounds, visibility, z-order, animation type, direction, and timing |
| AC-005 | Re-running the same input produces the same classification and source directions |
| AC-006 | Invalid input and invalid bounds fail with actionable errors |
| AC-007 | Unit and integration tests pass without lint or type bypasses |

## 7. Testing Strategy

Unit tests cover PSD adapter mapping, bounds, classification, mode-based duration, direction, and manifest serialization. Contract tests verify the minimal active surface. Integration tests cover PSD-to-manifest handoff and the P0 end-to-end pipeline.
Fixture tests use the checked-in SYCAN PSD and verify the exact top-level layer order.

## References

[1]: ../../PRD.md "Product requirements for the sequential local controller"

[2]: ../../README.md "Developer onboarding and pipeline overview"

[3]: ../animator/FRD.md "Animator manifest consumer contract"
