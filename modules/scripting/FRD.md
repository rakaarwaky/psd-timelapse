# Scripting Module — Feature Requirements Document (FRD)

**Version:** 2.1.0  
**Status:** Ready for Implementation  
**Feature:** PSD Timelapse Scripting Module  
**Architecture:** Agentic Engineering System (AES)  

---

## 1. Metadata

| Field | Value |
|-------|-------|
| **Feature Name** | PSD Timelapse Scripting Module |
| **Document Version** | 2.1.0 |
| **Language** | English (Implementation-Agnostic) |
| **Related PRD** | PRD.md v2.0.0 |
| **Conformance** | ARCHITECTURE.md, RULES_AES.md v3.0 |

---

## 2. Overview

### 2.1 Context
The Scripting module acts as the "planning brain" of the PSD Timelapse pipeline. It is strictly responsible for **PSD analysis**, **narrative detection**, and **timeline strategizing**. It transforms raw layer data into a structured, story-driven Animation Plan, serving as the absolute source of truth for all downstream modules.

### 2.2 Goals
*   Extract the PSD layer hierarchy into pure Domain Models.
*   Classify the functional role of every layer (Background, Subject, Overlay, Text, Sketch).
*   Apply **Narrative Intelligence** to detect the design's story arc (buildup, climax, resolution).
*   Apply **Algorithmic Temperament** to introduce human-like speed and hesitation variations.
*   Generate a comprehensive Timeline inclusive of a Camera Plan and Action Sequences.

### 2.3 Non-Goals (Out of Scope)
*   ❌ Executing rendering processes or writing video files (Owned by: `rendering` module)
*   ❌ Compositing layers into pixel framebuffers (Owned by: `compositor` module)
*   ❌ Calculating mathematical Bezier interpolations or motion paths (Owned by: `animator` module)
*   ❌ Physical file I/O for output manifests (Owned by: `system` module)

---

## 3. Domain Model (Taxonomy First)

*All data types are defined in the shared taxonomy space. To comply with AES402, no primitive types (e.g., raw strings, integers) are permitted in Contract interface signatures; they must be wrapped in Value Objects (VOs).*

**Location:** `modules/shared/src/scripting/` (Feature-specific) and `modules/shared/src/common/` (Cross-cutting)

### 3.1 Core Value Objects
| Value Object | Core Attributes | Description |
| :--- | :--- | :--- |
| `LayerVO` | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | Pure representation of a single PSD layer. |
| `BoundsVO` | `x`, `y`, `width`, `height` | Spatial coordinates and dimensions. |
| `PsdDocumentVO` | `canvas_width`, `canvas_height`, `layers` | Pure representation of the entire PSD file. |
| `ComplexityMetricsVO` | `pixel_count`, `bound_area`, `child_count`, `mask_entropy` | Raw metrics determining how complex a layer is. |
| `ComplexityScoreVO` | `value`, `metrics` | Final calculated complexity weight. |
| `ClassifiedLayerVO` | `layer`, `category`, `complexity` | A layer that has been analyzed and tagged. |

### 3.2 Narrative & Temperament Value Objects (Key Differentiators)
| Value Object | Core Attributes | Description |
| :--- | :--- | :--- |
| `DesignNarrativeVO` | `arc`, `temperament`, `focus_points`, `beats` | The overarching story structure of the design. |
| `AlgorithmicTemperamentVO` | `speed_multiplier`, `variance_tolerance` | Profile dictating human-like timing variations. |
| `EmotionalBeatVO` | `timing_offset`, `intensity` | Pacing spikes mapped to the narrative arc. |
| `CameraKeyframeVO` | `position`, `zoom`, `easing`, `time` | A specific point in the camera's motion path. |
| `CameraPlanVO` | `keyframes`, `transition_type` | The complete camera movement strategy. |

### 3.3 Timeline Output Value Object
| Value Object | Core Attributes | Description |
| :--- | :--- | :--- |
| `TimelineActionVO` | `layer_id`, `start_time`, `duration`, `reveal_style` | Instructions for revealing a single layer. |
| `TimelineVO` | `total_duration`, `fps`, `actions`, `camera_plan`, `narrative` | **The final output** of the Scripting module. |

### 3.4 Constants & Enumerations
*Strictly literal values only (AES401).*
*   **LayerCategory:** `BACKGROUND`, `SUBJECT`, `OVERLAY`, `TEXT`, `SKETCH`, `ADJUSTMENT`
*   **NarrativeArc:** `BUILDUP`, `CLIMAX`, `RESOLUTION`, `DENOUEMENT`
*   **TemperamentProfile:** `CAUTIOUS`, `DELIBERATE`, `CONFIDENT`, `RAPID`
*   **RevealStyle:** `BRUSH`, `DRAG`, `FADE`, `INSTANT`
*   **Default Bounds:** `DEFAULT_FPS`, `MIN_LAYER_DURATION`, `MAX_LAYER_DURATION`

---

## 4. Contract Boundaries

*Contracts define *what* can be done, completely abstracted from *how* it is done. All contracts reside in the shared space.*

**Location:** `modules/shared/src/scripting/`

### 4.1 Ports (Outbound Interfaces)
*   **PSD Reader Port:** Accepts a file path abstraction, returns a `PsdDocumentVO`. Handles the raw translation of binary PSD data into our Taxonomy.
*   **Implementation Mapping:** Implemented by the `infrastructure_` layer.

### 4.2 Protocols (Inbound Interfaces)
*   **Layer Analyzer Protocol:** Accepts a `LayerVO` and `PsdDocumentVO`, returns a `ComplexityScoreVO`.
*   **Layer Classifier Protocol:** Accepts a `PsdDocumentVO`, returns a list of `ClassifiedLayerVO`.
*   **Narrative Resolver Protocol:** Accepts a list of `ClassifiedLayerVO`, returns a `DesignNarrativeVO`.
*   **Timeline Builder Protocol:** Accepts a `DesignNarrativeVO` and list of `ClassifiedLayerVO`, returns the final `TimelineVO`.
*   **Implementation Mapping:** Implemented by the `capabilities_` layer.

### 4.3 Aggregates (Facades)
*   **Scripting Aggregate:** Exposes a single execution method (takes file path abstraction, returns `TimelineVO`), hiding the internal orchestration complexity from the outer system.
*   **Implementation Mapping:** Implemented by the `agent_` layer.

---

## 5. Functional Requirements

### 5.1 PSD Analysis
*   **FR 1.1:** The system shall parse a PSD file via the PSD Reader Port and extract a complete `PsdDocumentVO`.
*   **FR 1.2:** The system shall validate PSD integrity (must contain >0 layers, valid format structure).
*   **FR 1.3:** The system shall calculate `ComplexityMetricsVO` for each layer based on pixel density, bounds area, child count, and mask entropy.
*   **FR 1.4:** The system shall classify each layer into a `LayerCategory` utilizing layer name heuristics, z-index positioning, and structural properties.

### 5.2 Narrative Intelligence
*   **FR 2.1:** The system shall detect the `NarrativeArc` by mapping layer order (e.g., Sketch/Background → Buildup, High-complexity Subject → Climax, Detail layers → Resolution).
*   **FR 2.2:** The system shall determine the `AlgorithmicTemperamentVO` based on the average complexity score and total layer count.
*   **FR 2.3:** The system shall calculate `EmotionalBeatVO` pacing intensity mapped across the total timeline duration.
*   **FR 2.4:** The system shall identify `focus_points` (spatial bounds) by clustering layers with high complexity scores to inform camera movement.

### 5.3 Timeline Generation
*   **FR 3.1:** The system shall calculate duration per layer using the formula: *base_duration = complexity_score × temperament_speed_multiplier*.
*   **FR 3.2:** The system shall assign a `RevealStyle` to each layer based on its `LayerCategory` (e.g., Sketch → BRUSH, Text → FADE).
*   **FR 3.3:** The system shall generate a `CameraPlanVO` containing keyframes for position and zoom, derived directly from the narrative `focus_points`.
*   **FR 3.4:** The system shall sequence all `TimelineActionVO` instances chronologically, allowing calculated overlaps for parallel layer reveals.

### 5.4 Agentic Behaviors
*   **FR 4.1 (Self-Validation):** The orchestrator must verify that the generated `TimelineVO` contains no invalid temporal overlaps or negative durations before releasing the output.
*   **FR 4.2 (Error Recovery):** If the Narrative Resolver fails to identify a clear pattern, the agent shall intercept the failure, fallback to the `DELIBERATE` temperament, and apply a simple sequential layer ordering.

---

## 6. Module Boundaries

### What Scripting DOES:
*   Reads raw PSD data → Translates to Domain Models.
*   Performs mathematical calculation of complexity and duration.
*   Strategizes the "story" and high-level camera targets.

### What Scripting DOES NOT DO:
| Action | Owning Module |
| :--- | :--- |
| Writing JSON/Manifest files to disk | `system` |
| Drawing pixels to screen/framebuffers | `compositor` |
| Calculating precise X,Y coordinates for frame 45 via Bezier curves | `animator` |
| Encoding video via FFmpeg | `rendering` |

---

## 7. Output Contract Flow

The Scripting Module produces a single, pure Domain Object consumed by downstream modules. It does not write intermediate files.

```mermaid
graph LR
    S[Scripting Module] -->|TimelineVO| A[Animator Module]
    A -->|AnimationStates| C[Compositor Module]
    C -->|FrameBuffer| R[Rendering Module]
```

---

## 8. AES Architecture Compliance Matrix

| Rule Group | Compliance Strategy in this Module |
| :--- | :--- |
| **AES101 / AES102 (Naming)** | All files strictly follow `[layer]_[concept]_[suffix]`. Capability and infrastructure files use flexible suffixes — any suffix is allowed except forbidden list (`_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate`). |
| **AES201 (Imports)** | Strict downward dependency. Implementations in `modules/scripting/src/` import exclusively from `modules/shared/` (Taxonomy/Contract). Zero sibling imports (e.g., Infrastructure does not import Capabilities). |
| **AES401 (Taxonomy Role)** | `_constant` files contain only enumerations/literals. `_error` files utilize dedicated Value Objects rather than raw primitives. |
| **AES402 (Contract Role)** | All Port, Protocol, and Aggregate interfaces strictly utilize Taxonomy VOs in their signatures. |
| **AES403 (Capabilities Role)** | Every file in the capabilities layer implements exactly one Protocol defined in the shared Contract layer. |
| **AES404 (Infrastructure Role)** | The infrastructure adapter implements the PSD Reader Port. It contains zero business logic, acting purely as a wrapper for the external PSD parsing tool. |
| **AES405 (Agent Role)** | The orchestrator implements the Aggregate contract. It coordinates a minimum of 4 distinct capabilities. It performs zero I/O operations and zero direct mathematical calculations. |
| **AES503 / AES504 (Orphans)** | All capabilities and infrastructure implementations are explicitly instantiated and wired within the Root Container. |
| **AES505 (Agent Orphan)** | The Agent (implementing the Aggregate) is directly accessed by the Surface layer. |

---

## 9. Architectural Wiring & File Inventory

The module is strictly divided into **Shared Definitions** (interfaces and domain models) and **Feature Implementations** (execution logic).

### 9.1 Shared Definitions 
**Location:** `modules/shared/src/scripting/` (Feature) & `modules/shared/src/common/` (Cross-cutting)

| File | Layer | Role |
| :--- | :--- | :--- |
| `taxonomy_scripting_vo` | Taxonomy | Core data structures (LayerVO, TimelineVO, etc.) |
| `taxonomy_scripting_entity` | Taxonomy | Reserved for stateful domain concepts |
| `taxonomy_scripting_error` | Taxonomy | Domain-specific exception types |
| `taxonomy_scripting_event` | Taxonomy | Domain facts (Started, Completed, Failed) |
| `taxonomy_scripting_constant` | Taxonomy | Enumerations and literal defaults |
| `contract_psd_reader_port` | Contract | Outbound interface for PSD reading |
| `contract_scripting_protocol` | Contract | Inbound interfaces for capabilities |
| `contract_scripting_aggregate` | Contract | Facade interface for surface interaction |

### 9.2 Feature Implementations
**Location:** `modules/scripting/src/` (Flat structure, no taxonomy/contract files allowed here)

| File | Layer | Implements | Responsibility |
| :--- | :--- | :--- | :--- |
| `capabilities_layer_inspector` | Capabilities | Layer Analyzer Protocol | Calculates complexity scores |
| `capabilities_layer_classifier` | Capabilities | Layer Classifier Protocol | Tags layers with categories |
| `capabilities_narrative_resolver` | Capabilities | Narrative Resolver Protocol | Detects story arc and temperament |
| `capabilities_timeline_builder` | Capabilities | Timeline Builder Protocol | Assembles final TimelineVO |
| `capabilities_duration_calculator` | Capabilities | *(Internal)* | Helper for duration math |
| `capabilities_scripting_transformer` | Capabilities | *(Internal)* | Helper for data mapping |
| `infrastructure_psd_tools_adapter` | Infrastructure | PSD Reader Port | Wraps external PSD parsing library |
| `agent_scripting_orchestrator` | Agent | Scripting Aggregate | Pipeline coordination and error recovery |
| `surface_scripting_command` | Surface | *(None - Smart)* | CLI/API entry trigger |
| `root_scripting_container` | Root | *(None - DI)* | Dependency injection composition |

---

## 10. Non-Functional Requirements

| ID | Category | Requirement |
| :--- | :--- | :--- |
| NFR-1 | Performance | Analysis of a 100MB PSD file (approx 50 layers) must complete in under 5 seconds. |
| NFR-2 | Scalability | Must safely process PSD files containing up to 500 layers. |
| NFR-3 | Memory | Peak memory utilization during the analysis phase must not exceed 2GB. |
| NFR-4 | Purity | The Capabilities layer must be completely free of side-effects (no I/O, no network calls). |

---

## 11. Error Handling & Fallback Strategy

| Scenario | Mechanism | Agent Action |
| :--- | :--- | :--- |
| File is not a valid PSD / Corrupt | PSD Reader Port raises a `PsdValidationError` | Agent halts pipeline, propagates error to Surface. |
| PSD contains 0 layers | Classifier returns an empty list | Agent triggers fallback: returns an empty `TimelineVO` with 0 duration. |
| Narrative pattern fails to resolve | Resolver raises a `NarrativePlanningError` | Agent catches error, forces `DELIBERATE` temperament, and retries resolution with simple sequential logic. |

---

## 12. Acceptance Criteria

*   **AC-1 (Structure):** Zero taxonomy or contract files exist in `modules/scripting/src/`. They reside strictly in `modules/shared/src/scripting/`.
*   **AC-2 (AES102):** Zero files in the capabilities or infrastructure layers utilize forbidden suffixes (`_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate`). Flexible suffixes like `_generator`, `_planner`, `_analysis`, `_enrichment` are permitted per AES102 flexible policy.
*   **AES201 (Imports):** Static analysis confirms zero cross-layer import violations within `modules/scripting/src/`.
*   **AC-3 (Domain):** Submitting a PSD with 5 layers yields a `TimelineVO` containing exactly 5 `TimelineActionVO` instances.
*   **AC-4 (Domain):** The `TimelineVO.camera_plan` contains a minimum of 2 `CameraKeyframeVO` instances (start and end states).
*   **AC-5 (Domain):** The `DesignNarrativeVO.temperament` is never null; it always contains a valid profile (due to agent fallback logic).
*   **AC-6 (Architecture):** The `root_scripting_container` successfully resolves all dependencies, proving no orphaned code exists (AES503/504).
