# FRD — Shared Contracts and Taxonomy

**Audience:** Engineers maintaining cross-module contracts and value objects.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Reference

- [Project PRD](../../PRD.md)
- [Scripting FRD](../scripting/FRD.md)
- [Animator FRD](../animator/FRD.md)
- [Compositor FRD](../compositor/FRD.md)
- [Renderer FRD](../renderer/FRD.md)
- [Backlog](BACKLOG.md)

## System Overview

The Shared module contains contracts, protocols, value objects, entities, constants, and domain errors used by feature modules. It does not own PSD parsing, animation algorithms, composition, encoding, web transport, or orchestration logic.

```text
shared contracts/taxonomy
        ↑ consumed by
scripting · animator · compositor · renderer · system · cli · api
```

## Functional Requirements

### FR-SHARED-001: Define stable contracts

- **Description**: Protocols shall define the boundary between readers, validators, manifest writers, timeline processors, compositors, renderers, encoders, controllers, and surfaces. Contracts must describe behavior without embedding feature implementation.
- **Input**: Cross-module behavior contracts (protocol and aggregate interfaces).
- **Output**: Stable contract modules imported by every feature module.
- **Business Rules**: A contract defines the public promise only; it does not embed feature implementation.
- **Edge Cases**: A protocol whose method set is frozen after release must accept only additive optional parameters.
- **Error Handling**: A contract that imports a capability implementation stops the build at the import-matrix gate.

### FR-SHARED-002: Define typed domain values

- **Description**: Value objects and entities shall represent paths, dimensions, frame rates, layer metadata, animation states, progress, pipeline stages, and domain errors. Values must validate their own local invariants where appropriate.
- **Input**: Raw domain data from module outputs and operator configuration.
- **Output**: Typed shared value objects and entities used across module boundaries.
- **Business Rules**: A value validates its own local invariants; features do not re-validate already-validated shared values.
- **Edge Cases**: A dimension, path, or frame-rate value with NaN, negative, or zero inputs is rejected at construction.
- **Error Handling**: An invalid value reports the domain error type that names the failing invariant.

### FR-SHARED-003: Preserve manifest compatibility

- **Description**: Shared manifest types shall preserve layer identity, ordering, bounds, visibility, animation type, direction, visible range, keyframes, brush pressure/path, and camera state across module handoffs.
- **Input**: Scripting and Animator manifests plus camera and run state.
- **Output**: Shared manifest value objects consumed by Compositor and Renderer.
- **Business Rules**: A consumer never mutates the upstream manifest; it reads the shared type and projects its own view.
- **Edge Cases**: A manifest field dropped by a future producer is detected as a schema mismatch, not silently defaulted.
- **Error Handling**: A schema mismatch stops execution with a validation error naming the missing field.

### FR-SHARED-004: Define controller state values

- **Description**: The shared pipeline-state contract shall expose `IDLE`, `VALIDATING`, `PLANNING`, `ANIMATING`, `COMPOSITING`, `ENCODING`, `COMPLETED`, `FAILED`, and `CANCELLED`, together with progress snapshots and cancellation errors.
- **Input**: Lifecycle transitions emitted by the System controller.
- **Output**: Shared pipeline-state, progress-snapshot, and cancellation-error value objects.
- **Business Rules**: State names are the closed set above; a feature adds a new state only through this shared contract.
- **Edge Cases**: A cancellation during `ENCODING` surfaces as a cancellation error carrying the partial-run position.
- **Error Handling**: An unknown or out-of-order transition reports a domain error, not a silent state change.

#### Ownership Rules

| Concern | Owner |
|---|---|
| PSD semantics & layer classification | Scripting |
| Motion and brush keyframes | Animator |
| 2.5D scene graph & SceneFrame stream | Compositor |
| Frame rasterization & FFmpeg encoding | Renderer |
| Process state, lifecycle, and progress | System / Controller |
| CLI / API / Dashboard interaction | Surfaces (CLI, API, Packages) |
| Shared types, protocols, and contracts | Shared |

Shared code shall not import feature implementation modules to perform work. Feature modules may consume Shared contracts according to the repository's dependency direction.

#### Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | Contracts are importable without optional runtime side effects |
| AC-002 | Manifest types preserve required P0 fields without lossy conversion |
| AC-003 | Pipeline state and progress values support all documented terminal/active states |
| AC-004 | Domain errors are specific enough for controller and surface reporting |
| AC-005 | Shared code contains no feature orchestration or duplicate business logic |

#### Testing Strategy

Unit tests cover value-object validation, constants, manifest serialization, state transitions, and domain errors. Contract tests verify concrete capability implementations satisfy the expected protocol shape. Integration tests validate shared objects at module handoffs.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | one method covering all capabilities |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | one row per public method |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| {...} | {...} | {...} | {...} |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## Test Scenarios

{

- {...}

## Assumptions & Constraints

{...}

## Glossary

{

- **Term**: {...}
