# FRD — Shared Contracts and Taxonomy

**Audience:** Engineers maintaining cross-module contracts and value objects.

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

## Feature Overview

The Shared module contains contracts, protocols, value objects, entities, constants, and domain errors used by feature modules. It does not own PSD parsing, animation algorithms, composition, encoding, web transport, or orchestration logic.

```text
shared contracts/taxonomy
        ↑ consumed by
scripting · animator · compositor · renderer · system · cli · api
```

Shared code shall not import feature implementation modules to perform work. Feature modules may consume Shared contracts according to the repository's dependency direction.

## Functional Requirements

### FR-SHARED-001: Define stable contracts

**Description:** Protocols shall define the boundary between readers, validators, manifest writers, timeline processors, compositors, renderers, encoders, controllers, and surfaces. Contracts must describe behavior without embedding feature implementation.

#### Business Logic

- A contract defines the public promise only; it does not embed feature implementation.
- Shared code shall not import feature implementation modules to perform work.
- Feature modules may consume Shared contracts according to the repository's dependency direction.
- Ownership rules: PSD semantics and layer classification are owned by Scripting; motion and brush keyframes by Animator; 2.5D scene graph and SceneFrame stream by Compositor; frame rasterization and FFmpeg encoding by Renderer; process state, lifecycle, and progress by System; CLI, API, and dashboard interaction by Surfaces; shared types, protocols, and contracts by Shared.

#### Edge Cases

- A protocol whose method set is frozen after release must accept only additive optional parameters.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Cross-module behavior contracts (protocol and aggregate interfaces). |
| **Output** | Stable contract modules imported by every feature module. |
| Protocol | Protocol interfaces in the shared contract layer under each domain folder. |
| **Method** | Contract classes declare method signatures only; bodies are `...`. |
| **Event** | None |
| **Error** | A contract that imports a capability implementation stops the build at the import-matrix gate. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A contract is imported by a feature module | The import-matrix gate runs | The import is legal and no cycle is reported |
| A contract imports a capability implementation | The import-matrix gate runs | The build stops with a violation naming the offending import |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Contract import-matrix violations | 0 |

### FR-SHARED-002: Define typed domain values

**Description:** Value objects and entities shall represent paths, dimensions, frame rates, layer metadata, animation states, progress, pipeline stages, and domain errors. Values must validate their own local invariants where appropriate.

#### Business Logic

- A value validates its own local invariants; features do not re-validate already-validated shared values.
- Each value object is frozen and immutable once constructed.

#### Edge Cases

- A dimension, path, or frame-rate value with NaN, negative, or zero inputs is rejected at construction.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Raw domain data from module outputs and operator configuration. |
| **Output** | Typed shared value objects and entities used across module boundaries. |
| Protocol | Value objects in the shared taxonomy layer under each domain folder. |
| **Method** | Value objects validate local invariants at construction; features do not re-validate. |
| **Event** | None |
| **Error** | An invalid value reports the domain error type that names the failing invariant. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A dimension with zero width is passed | The value object is constructed | A domain error naming the zero invariant is raised |
| A valid path value is constructed | The value object is used across modules | No re-validation errors are raised by consumers |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Domain error coverage for invalid inputs | 100% of documented invariants |

### FR-SHARED-003: Preserve manifest compatibility

**Description:** Shared manifest types shall preserve layer identity, ordering, bounds, visibility, animation type, direction, visible range, keyframes, brush pressure/path, and camera state across module handoffs.

#### Business Logic

- A consumer never mutates the upstream manifest; it reads the shared type and projects its own view.
- Manifest types are loss-free: no P0 field is dropped or lossily converted.

#### Edge Cases

- A manifest field dropped by a future producer is detected as a schema mismatch, not silently defaulted.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Scripting and Animator manifests plus camera and run state. |
| **Output** | Shared manifest value objects consumed by Compositor and Renderer. |
| Protocol | Manifest value objects in the shared taxonomy layer. |
| **Method** | Manifest VOs are read-only; consumers project their own views. |
| **Event** | None |
| **Error** | A schema mismatch stops execution with a validation error naming the missing field. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A valid manifest is read by a consumer | The consumer projects its own view | The upstream manifest is unchanged and the view is complete |
| A manifest field is missing | The manifest is validated | A schema mismatch error naming the missing field is raised |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Manifest field loss rate | 0% |

### FR-SHARED-004: Define controller state values

**Description:** The shared pipeline-state contract shall expose `IDLE`, `VALIDATING`, `PLANNING`, `ANIMATING`, `COMPOSITING`, `ENCODING`, `COMPLETED`, `FAILED`, and `CANCELLED`, together with progress snapshots and cancellation errors.

#### Business Logic

- State names are the closed set above; a feature adds a new state only through this shared contract.
- Progress snapshots and cancellation errors are value objects consumed by the System controller and surfaces.

#### Edge Cases

- A cancellation during `ENCODING` surfaces as a cancellation error carrying the partial-run position.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Lifecycle transitions emitted by the System controller. |
| **Output** | Shared pipeline-state, progress-snapshot, and cancellation-error value objects. |
| Protocol | Pipeline-state, progress-snapshot, and cancellation-error value objects in the shared system taxonomy layer. |
| **Method** | State values are immutable; transitions are reported by the controller. |
| **Event** | Cancellation errors carry the partial-run position. |
| **Error** | An unknown or out-of-order transition reports a domain error, not a silent state change. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A cancellation occurs during ENCODING | The cancellation error is reported | The error carries the partial-run position |
| An out-of-order state transition is reported | The state value is validated | A domain error naming the invalid transition is raised |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Pipeline state transition error rate | 0% |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | N/A — shared module has no agent; feature agents consume these contracts |
| Aggregate | Feature aggregates in the feature modules implement the shared protocols |
| Method | Protocol methods declared in the shared contract layer |
| Request | Value objects in the shared taxonomy layer |
| Response | Value objects in the shared taxonomy layer |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
