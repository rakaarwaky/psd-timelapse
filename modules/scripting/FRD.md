# Scripting Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Scripting module acts as the "planning brain" of the PSD Timelapse pipeline. It transforms raw PSD layer data into a structured Animation Plan for downstream modules.

### 1.2 Responsibilities

* Parse PSD layer hierarchy into Domain Models
* Classify layers (Background, Subject, Overlay, Text, Sketch)
* Detect design narrative (buildup, climax, resolution)
* Apply temperament for human-like timing variations
* Generate Timeline with Camera Plan and Actions

### 1.3 Ownership Boundaries

| Action                   | Owner               |
| :----------------------- | :------------------ |
| PSD analysis & narrative | **scripting** |
| Bezier motion paths      | animator            |
| Layer compositing        | compositor          |
| Video encoding           | rendering           |
| File I/O for manifests   | system              |

---

## 2. Domain Model

*All data types use Value Objects (no primitives in contract signatures per AES402).*

### 2.1 Shared Structures (Cross-Module)

| Structure                 | Attributes                                                             | Used By                         |
| :------------------------ | :--------------------------------------------------------------------- | :------------------------------ |
| **Layer**           | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | animator, compositor, scripting |
| **Bounds**          | `x`, `y`, `width`, `height`                                    | animator, compositor, system    |
| **Document**        | `canvas_width`, `canvas_height`, `layers`                        | all modules                     |
| **Timeline Action** | `layer_id`, `start_time`, `duration`, `reveal_style`           | animator, compositor            |
| **Timeline**        | `total_duration`, `fps`, `actions`                               | animator, rendering             |

### 2.2 Feature-Specific Structures (Scripting Only)

| Structure                         | Attributes                                                         | Purpose                      |
| :-------------------------------- | :----------------------------------------------------------------- | :--------------------------- |
| **Complexity Metrics**      | `pixel_count`, `bound_area`, `child_count`, `mask_entropy` | Layer complexity calculation |
| **Complexity Score**        | `value`, `metrics`                                             | Final complexity weight      |
| **Classified Layer**        | `layer`, `category`, `complexity`                            | Layer with analysis results  |
| **Design Narrative**        | `arc`, `temperament`, `focus_points`, `beats`              | Story structure              |
| **Algorithmic Temperament** | `speed_multiplier`, `variance_tolerance`                       | Human-like timing            |
| **Emotional Beat**          | `timing_offset`, `intensity`                                   | Pacing spikes                |
| **Camera Keyframe**         | `position`, `zoom`, `easing`, `time`                       | Camera motion point          |
| **Camera Plan**             | `keyframes`, `transition_type`                                 | Camera strategy              |

### 2.3 Constants

**Shared:** `BRUSH`, `DRAG`, `FADE`, `INSTANT`, `DEFAULT_FPS`, `MIN_LAYER_DURATION`, `MAX_LAYER_DURATION`

**Feature-specific:** `BACKGROUND`, `SUBJECT`, `OVERLAY`, `TEXT`, `SKETCH`, `BUILDUP`, `CLIMAX`, `RESOLUTION`, `CAUTIOUS`, `DELIBERATE`, `CONFIDENT`, `RAPID`

---

## 3. Contracts

### 3.1 Ports (Outbound)

* **PSD Reader Port:** File path → Document structure. Implemented by infrastructure.

### 3.2 Protocols (Inbound)

* **Layer Analyzer:** Layer + Document → Complexity Score
* **Layer Classifier:** Document → Classified Layers
* **Narrative Resolver:** Classified Layers → Design Narrative
* **Timeline Builder:** Narrative + Classified Layers → Timeline

### 3.3 Aggregate (Facade)

* **Scripting Aggregate:** File path → Timeline. Hides orchestration from surface.

---

## 4. Functional Requirements

### 4.1 PSD Analysis

* FR 1.1: Parse PSD via Reader Port, extract Document
* FR 1.2: Validate integrity (>0 layers, valid structure)
* FR 1.3: Calculate Complexity Metrics per layer
* FR 1.4: Classify layers by name heuristics and position

### 4.2 Narrative Intelligence

* FR 2.1: Detect Narrative Arc from layer order
* FR 2.2: Determine Temperament from complexity average
* FR 2.3: Calculate Emotional Beat pacing
* FR 2.4: Identify focus points for camera movement

### 4.3 Timeline Generation

* FR 3.1: Duration = complexity × temperament multiplier
* FR 3.2: Assign Reveal Style by Layer Category
* FR 3.3: Generate Camera Plan from focus points
* FR 3.4: Sequence Timeline Actions with overlaps

### 4.4 Agentic Behaviors

* FR 4.1: Validate Timeline (no overlaps, no negative durations)
* FR 4.2: Fallback to DELIBERATE temperament on narrative failure

---

## 5. Output Flow

```
Scripting → Timeline → Animator → AnimationStates → Compositor → FrameBuffer → Rendering
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)

* Pattern: `[layer]_[concept]_[suffix]`
* Capabilities/Infrastructure: flexible suffix (avoid `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate`)
* Agent: `_orchestrator` only
* Surface: `_command`, `_controller`, etc.
* Root: `_container`, `_entry`

### 6.2 Imports (AES201)

```
taxonomy_*     → taxonomy_* only
contract_*     → taxonomy_*, contract_*
capabilities_* → taxonomy_*, contract_*
infrastructure_* → taxonomy_*, contract_*
agent_*        → taxonomy_*, contract_aggregate/port/protocol
surface_*      → taxonomy_*, contract_aggregate_*
root_*         → ALL layers
```

### 6.3 Roles

* **Taxonomy:** Pure models, no logic (AES401)
* **Contract:** Interfaces use VO types, no primitives (AES402)
* **Capabilities:** Implement protocols, no I/O (AES403)
* **Infrastructure:** Implement ports, no business logic (AES404)
* **Agent:** Coordinate 2+ capabilities, no direct I/O (AES405)

---

## 7. Non-Functional Requirements

| ID    | Requirement                                |
| :---- | :----------------------------------------- |
| NFR-1 | 100MB PSD (50 layers) analysis < 5 seconds |
| NFR-2 | Support up to 500 layers                   |
| NFR-3 | Peak memory < 2GB                          |
| NFR-4 | Capabilities layer: zero side-effects      |

---

## 8. Error Handling

| Scenario                   | Fallback                                       |
| :------------------------- | :--------------------------------------------- |
| Invalid/corrupt PSD        | Halt, propagate error to surface               |
| 0 layers                   | Return empty Timeline                          |
| Narrative resolution fails | Force DELIBERATE temperament, sequential order |

---

## 9. Acceptance Criteria

* AC-1: Each layer has at least one file with correct prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 5-layer PSD → Timeline with 5 actions
* AC-5: Camera Plan has minimum 2 keyframes
* AC-6: Temperament never null (fallback ensures)
* AC-7: Root container resolves all dependencies (no orphans)

## See Also

| Document                          | Role                                                                    |
| --------------------------------- | ----------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Capability pipeline, World-Camera-Viewport model, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, orphan detection (AES501-506)    |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                          |
