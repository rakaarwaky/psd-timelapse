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

*All data types are defined in the taxonomy space. To comply with AES402, no primitive types are permitted in Contract interface signatures; they must be wrapped in Value Objects.*

### 3.1 Shared Data Structures (Cross-Module)

*These structures are used by multiple modules (animator, compositor, rendering). Define in `modules/shared/`.*

**Layer:**
- Attributes: `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index`
- Used by: animator (motion), compositor (blending), scripting (analysis)

**Bounds:**
- Attributes: `x`, `y`, `width`, `height`
- Used by: animator (positioning), compositor (framing), system (coordinates)

**Document:**
- Attributes: `canvas_width`, `canvas_height`, `layers`
- Used by: all modules (input context)

**Timeline Action:**
- Attributes: `layer_id`, `start_time`, `duration`, `reveal_style`
- Used by: animator (execution), compositor (sequencing)

**Timeline:**
- Attributes: `total_duration`, `fps`, `actions`
- Used by: animator (pacing), rendering (frame count)

### 3.2 Feature-Specific Structures (Scripting Only)

*These structures are internal to scripting module. Define in `modules/scripting/src/`.*

**Complexity Metrics:**
- Attributes: `pixel_count`, `bound_area`, `child_count`, `mask_entropy`
- Purpose: Raw metrics for layer complexity calculation

**Complexity Score:**
- Attributes: `value`, `metrics`
- Purpose: Final calculated complexity weight

**Classified Layer:**
- Attributes: `layer`, `category`, `complexity`
- Purpose: Layer with analysis results attached

**Design Narrative:**
- Attributes: `arc`, `temperament`, `focus_points`, `beats`
- Purpose: Story structure of the design

**Algorithmic Temperament:**
- Attributes: `speed_multiplier`, `variance_tolerance`
- Purpose: Human-like timing variations

**Emotional Beat:**
- Attributes: `timing_offset`, `intensity`
- Purpose: Pacing spikes in narrative

**Camera Keyframe:**
- Attributes: `position`, `zoom`, `easing`, `time`
- Purpose: Single point in camera motion

**Camera Plan:**
- Attributes: `keyframes`, `transition_type`
- Purpose: Complete camera strategy

### 3.3 Constants & Enumerations
*Strictly literal values only (AES401).*

**Shared (cross-module):**
*   **Reveal Style:** `BRUSH`, `DRAG`, `FADE`, `INSTANT`
*   **Defaults:** `DEFAULT_FPS`, `MIN_LAYER_DURATION`, `MAX_LAYER_DURATION`

**Feature-specific (scripting only):**
*   **Layer Category:** `BACKGROUND`, `SUBJECT`, `OVERLAY`, `TEXT`, `SKETCH`, `ADJUSTMENT`
*   **Narrative Arc:** `BUILDUP`, `CLIMAX`, `RESOLUTION`, `DENOUEMENT`
*   **Temperament Profile:** `CAUTIOUS`, `DELIBERATE`, `CONFIDENT`, `RAPID`

---

## 4. Contract Boundaries

*Contracts define what can be done, completely abstracted from how it is done.*

### 4.1 Ports (Outbound Interfaces)
*   **PSD Reader Port:** Accepts a file path abstraction, returns a Document structure. Handles the raw translation of binary PSD data into our Taxonomy.
*   **Implementation:** Implemented by the infrastructure layer.

### 4.2 Protocols (Inbound Interfaces)
*   **Layer Analyzer:** Accepts Layer and Document structures, returns a Complexity Score.
*   **Layer Classifier:** Accepts a Document structure, returns a list of Classified Layers.
*   **Narrative Resolver:** Accepts Classified Layers, returns a Design Narrative.
*   **Timeline Builder:** Accepts Design Narrative and Classified Layers, returns the final Timeline.
*   **Implementation:** Implemented by the capabilities layer.

### 4.3 Aggregates (Facades)
*   **Scripting Aggregate:** Exposes a single execution method (takes file path, returns Timeline), hiding the internal orchestration complexity from the outer system.
*   **Implementation:** Implemented by the agent layer.

---

## 5. Functional Requirements

### 5.1 PSD Analysis
*   **FR 1.1:** The system shall parse a PSD file via the PSD Reader Port and extract a complete Document structure.
*   **FR 1.2:** The system shall validate PSD integrity (must contain >0 layers, valid format structure).
*   **FR 1.3:** The system shall calculate Complexity Metrics for each layer based on pixel density, bounds area, child count, and mask entropy.
*   **FR 1.4:** The system shall classify each layer into a Layer Category utilizing layer name heuristics, z-index positioning, and structural properties.

### 5.2 Narrative Intelligence
*   **FR 2.1:** The system shall detect the Narrative Arc by mapping layer order (e.g., Sketch/Background → Buildup, High-complexity Subject → Climax, Detail layers → Resolution).
*   **FR 2.2:** The system shall determine the Algorithmic Temperament based on the average complexity score and total layer count.
*   **FR 2.3:** The system shall calculate Emotional Beat pacing intensity mapped across the total timeline duration.
*   **FR 2.4:** The system shall identify focus points (spatial bounds) by clustering layers with high complexity scores to inform camera movement.

### 5.3 Timeline Generation
*   **FR 3.1:** The system shall calculate duration per layer using the formula: *base_duration = complexity_score × temperament_speed_multiplier*.
*   **FR 3.2:** The system shall assign a Reveal Style to each layer based on its Layer Category (e.g., Sketch → BRUSH, Text → FADE).
*   **FR 3.3:** The system shall generate a Camera Plan containing keyframes for position and zoom, derived directly from the narrative focus points.
*   **FR 3.4:** The system shall sequence all Timeline Actions chronologically, allowing calculated overlaps for parallel layer reveals.

### 5.4 Agentic Behaviors
*   **FR 4.1 (Self-Validation):** The orchestrator must verify that the generated Timeline contains no invalid temporal overlaps or negative durations before releasing the output.
*   **FR 4.2 (Error Recovery):** If the Narrative Resolver fails to identify a clear pattern, the agent shall intercept the failure, fallback to the DELIBERATE temperament, and apply a simple sequential layer ordering.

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

## 9. Architectural Wiring

The module follows AES 7-layer architecture. Each layer has specific responsibilities and import rules.

### 9.1 Layer Responsibilities

| Layer | Prefix | Count | Responsibility |
| :--- | :--- | :--- | :--- |
| **Taxonomy** | `taxonomy_` | 4-5 | Pure domain models: VOs, entities, errors, events, constants |
| **Contract** | `contract_` | 3 | Interfaces: Port (outbound), Protocol (inbound), Aggregate (facade) |
| **Capabilities** | `capabilities_` | N | Business logic implementing protocols. Flexible suffix policy. |
| **Infrastructure** | `infrastructure_` | 1-2 | External tool wrappers implementing ports |
| **Agent** | `agent_` | 1 | Orchestrator coordinating capabilities via contracts |
| **Surface** | `surface_` | 1 | Entry point (CLI/API trigger) |
| **Root** | `root_` | 1 | DI container wiring all dependencies |

### 9.2 Import Rules (AES201)

```
taxonomy_*     → taxonomy_* only
contract_*     → taxonomy_*, contract_*
capabilities_* → taxonomy_*, contract_*
infrastructure_* → taxonomy_*, contract_*
agent_*        → taxonomy_*, contract_aggregate_*, contract_port_*, contract_protocol_*
surface_*      → taxonomy_*, contract_aggregate_*
root_*         → ALL layers
```

### 9.3 Suffix Policy (AES102)

| Layer | Policy | Notes |
| :--- | :--- | :--- |
| Taxonomy | Strict | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_utility`, `_helper` |
| Contract | Strict | `_port`, `_protocol`, `_aggregate` |
| Capabilities | **Flexible** | Any suffix except forbidden: `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate` |
| Infrastructure | **Flexible** | Same forbidden list as capabilities |
| Agent | Strict | `_orchestrator` only |
| Surface | Strict | `_command`, `_controller`, `_page`, etc. |
| Root | Strict | `_container`, `_entry` |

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

*   **AC-1 (Structure):** Each layer (taxonomy, contract, capabilities, infrastructure, agent, surface, root) has at least one file with the correct prefix.
*   **AC-2 (AES102):** Zero files in capabilities or infrastructure layers utilize forbidden suffixes (`_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate`).
*   **AC-3 (AES201):** Static analysis confirms zero cross-layer import violations.
*   **AC-4 (Domain):** Submitting a PSD with 5 layers yields a `TimelineVO` containing exactly 5 `TimelineActionVO` instances.
*   **AC-5 (Domain):** The `TimelineVO.camera_plan` contains a minimum of 2 `CameraKeyframeVO` instances (start and end states).
*   **AC-6 (Domain):** The `DesignNarrativeVO.temperament` is never null; it always contains a valid profile (due to agent fallback logic).
*   **AC-7 (Architecture):** The root container successfully resolves all dependencies, proving no orphaned code exists (AES503/504).
