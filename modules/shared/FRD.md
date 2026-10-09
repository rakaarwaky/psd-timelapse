# FRD — Shared Contracts and Taxonomy

**Audience:** Engineers maintaining cross-module contracts and value objects.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

[1]: ../../PRD.md "Product requirements and state machine"

[2]: ../scripting/FRD.md "Scripting manifest contract"

[3]: ../animator/FRD.md "Animator manifest contract"

[4]: ../compositor/FRD.md "Compositor frame contract"

[5]: ../renderer/FRD.md "Renderer rasterization and video encoding contract"

[6]: ../system/FRD.md "System controller and lifecycle contract"

[7]: ../cli/FRD.md "CLI surface contract"

[8]: ../api/FRD.md "Web API transport contract"

## References

[1]: ../../PRD.md "Product requirements and state machine"

[2]: ../scripting/FRD.md "Scripting manifest contract"

[3]: ../animator/FRD.md "Animator manifest contract"

[4]: ../compositor/FRD.md "Compositor frame contract"

[5]: ../renderer/FRD.md "Renderer rasterization and video encoding contract"

[6]: ../system/FRD.md "System controller and lifecycle contract"

[7]: ../cli/FRD.md "CLI surface contract"

[8]: ../api/FRD.md "Web API transport contract"

## 1. System Overview

The Shared module contains contracts, protocols, value objects, entities, constants, and domain errors used by feature modules. It does not own PSD parsing, animation algorithms, composition, encoding, web transport, or orchestration logic.

```text
shared contracts/taxonomy
        ↑ consumed by
scripting · animator · compositor · renderer · system · cli · api
```

## 2. Functional Requirements

#### FR-001: Define stable contracts
Protocols shall define the boundary between readers, validators, manifest writers, timeline processors, compositors, renderers, encoders, controllers, and surfaces. Contracts must describe behavior without embedding feature implementation.

#### FR-002: Define typed domain values
Value objects and entities shall represent paths, dimensions, frame rates, layer metadata, animation states, progress, pipeline stages, and domain errors. Values must validate their own local invariants where appropriate.

#### FR-003: Preserve manifest compatibility
Shared manifest types shall preserve layer identity, ordering, bounds, visibility, animation type, direction, visible range, keyframes, brush pressure/path, and camera state across module handoffs.

#### FR-004: Define controller state values
The shared pipeline-state contract shall expose `IDLE`, `VALIDATING`, `PLANNING`, `ANIMATING`, `COMPOSITING`, `ENCODING`, `COMPLETED`, `FAILED`, and `CANCELLED`, together with progress snapshots and cancellation errors.

#### 3. Ownership Rules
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

#### 4. Acceptance Criteria
| ID | Acceptance criterion |
|---|---|
| AC-001 | Contracts are importable without optional runtime side effects |
| AC-002 | Manifest types preserve required P0 fields without lossy conversion |
| AC-003 | Pipeline state and progress values support all documented terminal/active states |
| AC-004 | Domain errors are specific enough for controller and surface reporting |
| AC-005 | Shared code contains no feature orchestration or duplicate business logic |

#### 5. Testing Strategy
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
