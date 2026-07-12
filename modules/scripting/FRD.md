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


| Action                   | Owner         |
| :------------------------- | :-------------- |
| PSD analysis & narrative | **scripting** |
| Bezier motion paths      | animator      |
| Layer compositing        | compositor    |
| Video encoding           | rendering     |
| Manifest persistence     | system        |

---

## 2. Domain Model

*All data types use Value Objects (no primitives in contract signatures per AES402).*

### 2.1 Shared Structures (Cross-Module)


| Structure           | Attributes                                                 | Used By                         |
| :-------------------- | :----------------------------------------------------------- | :-------------------------------- |
| **Layer**           | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | animator, compositor, scripting |
| **Bounds**          | `x`, `y`, `width`, `height`                                | animator, compositor, system    |
| **Document**        | `canvas_width`, `canvas_height`, `layers`                  | all modules                     |
| **Timeline Action** | `layer_id`, `start_time`, `duration`, `reveal_style`       | animator, compositor            |
| **Timeline**        | `total_duration`, `fps`, `actions`                         | animator, rendering             |

### 2.2 Feature-Specific Structures (Scripting Only)


| Structure               | Attributes                                                 | Purpose                      |
| :------------------------ | :----------------------------------------------------------- | :----------------------------- |
| **Complexity Metrics**  | `pixel_count`, `bound_area`, `child_count`, `mask_entropy` | Layer complexity calculation |
| **Complexity Score**    | `value`, `metrics`                                         | Final complexity weight      |
| **Classified Layer**    | `layer`, `category`, `complexity`                          | Layer with analysis results  |
| Algorithmic Temperament | `speed_multiplier`, `variance_tolerance`                   | Human-like timing            |
| Camera Plan             | `keyframes`, `transition_type`                             | Camera strategy              |
| Camera Keyframe         | `position`, `zoom`, `easing`, `time`                       | Camera motion point          |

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
| :------ | :------------------------------------------- |
| NFR-1 | 100MB PSD (50 layers) analysis < 5 seconds |
| NFR-2 | Support up to 500 layers                   |
| NFR-3 | Peak memory < 2GB                          |
| NFR-4 | Capabilities layer: zero side-effects      |

---

## 8. Error Handling


| Scenario                   | Fallback                                       |
| :--------------------------- | :----------------------------------------------- |
| Invalid/corrupt PSD        | Halt, propagate error to surface               |
| 0 layers                   | Return empty Timeline                          |
| Narrative resolution fails | Force DELIBERATE temperament, sequential order |

---

## 9. Acceptance Criteria

* AC-1: Every capability uses the correct naming prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 5-layer PSD → Timeline with 5 actions
* AC-5: Camera Plan has minimum 2 keyframes
* AC-6: Temperament never null (fallback ensures)
* AC-7: Root composition resolves all dependencies (no orphans)

---

## 10. Testing Strategy

> This document specifies behavior in terms of enduring capabilities and
> observable outcomes. It deliberately avoids naming source files or concrete
> routines, so it remains valid as implementations evolve.

### 10.1 Test Architecture

* **Production code:** capability implementations (pure logic, no I/O).
* **Test suites:**
  * *Unit* — isolated capability behavior.
  * *Integration* — cross-capability interaction.
  * *Contract* — protocol/port compliance.
  * *Fixtures* — mock layer documents and classification results.

### 10.2 Test Pyramid


| Layer           | Scope                         | Count Target        | Tools              |
| ----------------- | ------------------------------- | --------------------- | -------------------- |
| **Unit**        | Single capability             | 70% of total        | pytest             |
| **Integration** | 2-3 capability interaction    | 20% of total        | pytest + fixtures  |
| **Contract**    | Protocol compliance           | 10% of total        | pytest + ABC check |
| **E2E**         | Full pipeline (PSD→Timeline) | Critical paths only | pytest + real PSD  |

### 10.3 Unit Tests

Each row describes a capability-under-test, the input condition, the expected
observable behavior, and its priority. Capabilities map to the protocols in
section 3.

#### 10.3.1 Layer Classification & Analysis Capability


| Test ID  | Capability Under Test        | Input Condition                                | Expected Behavior                | Priority |
| ---------- | ------------------------------ | ------------------------------------------------ | ---------------------------------- | ---------- |
| UT-LP-01 | Layer classification         | Background-positioned layer, dominant coverage | Category BACKGROUND, reveal NONE | P0       |
| UT-LP-02 | Layer classification         | Horizontally dominant layer (w/h > 2)          | Reveal BRUSH                     | P0       |
| UT-LP-03 | Layer classification         | Vertically dominant layer (h/w > 2)            | Reveal BRUSH                     | P0       |
| UT-LP-04 | Layer classification         | Standard layer                                 | Reveal DRAG                      | P0       |
| UT-LP-05 | Action duration resolution   | DRAG action                                    | Duration = DRAG constant         | P1       |
| UT-LP-06 | Action duration resolution   | BRUSH action                                   | Duration = BRUSH constant        | P1       |
| UT-LP-07 | Action duration resolution   | FADE action                                    | Duration = FADE constant         | P1       |
| UT-LP-08 | Alternating action selection | First index (0)                                | BRUSH                            | P1       |
| UT-LP-09 | Alternating action selection | Second index (1)                               | DRAG                             | P1       |
| UT-LP-10 | Path direction resolution    | HORIZONTAL orientation + DRAG                  | VERTICAL path                    | P1       |
| UT-LP-11 | Start-time resolution        | PARALLEL strategy                              | Starts at intro duration         | P1       |
| UT-LP-12 | Start-time resolution        | STAGGERED strategy                             | Starts at current time           | P1       |

#### 10.3.2 Narrative Resolution Capability


| Test ID  | Capability Under Test   | Input Condition           | Expected Behavior                      | Priority |
| ---------- | ------------------------- | --------------------------- | ---------------------------------------- | ---------- |
| UT-NP-01 | Legacy mode resolution  | Organic session mode      | Returns same mode                      | P0       |
| UT-NP-02 | Legacy mode resolution  | "organic" string          | Maps to organic session                | P0       |
| UT-NP-03 | Legacy mode resolution  | "unknown" string          | Falls back to methodical construction  | P0       |
| UT-NP-04 | Legacy mode resolution  | Numeric input             | Falls back to methodical construction  | P1       |
| UT-NP-05 | Narrative creation      | 5 layers                  | Single chapter                         | P0       |
| UT-NP-06 | Narrative creation      | 25 layers, high diversity | Technical perspective                  | P1       |
| UT-NP-07 | Narrative creation      | 3 layers                  | Business perspective                   | P1       |
| UT-NP-08 | Raw duration estimation | 10 standard layers        | Total ≥ 10 × default action duration | P1       |
| UT-NP-09 | Tag generation          | 35 layers                 | "complexity:high" tag present          | P1       |
| UT-NP-10 | Tag generation          | Linear timelapse mode     | "mode:linear_timelapse" tag present    | P1       |

#### 10.3.3 Timeline Construction Capability


| Test ID  | Capability Under Test   | Input Condition       | Expected Behavior            | Priority |
| ---------- | ------------------------- | ----------------------- | ------------------------------ | ---------- |
| UT-TP-01 | Timeline creation       | 3 layers, STAGGERED   | 3 actions, non-overlapping   | P0       |
| UT-TP-02 | Timeline creation       | 3 layers, PARALLEL    | 3 actions, shared start time | P0       |
| UT-TP-03 | Timeline creation       | Empty layer set       | Timeline with 0 actions      | P1       |
| UT-TP-04 | Smart timeline planning | 5 layers              | Timeline with actions        | P1       |
| UT-TP-05 | Smart timeline planning | Bottom layer excluded | One fewer action             | P1       |
| UT-TP-06 | Sequence plan building  | Valid narrative       | Plan with render segments    | P1       |
| UT-TP-07 | Sequence plan building  | Zero total frames     | Total frames defaults to fps | P2       |

#### 10.3.4 Validation Capability


| Test ID  | Capability Under Test       | Input Condition                         | Expected Behavior       | Priority |
| ---------- | ----------------------------- | ----------------------------------------- | ------------------------- | ---------- |
| UT-VD-01 | Compliance level resolution | "strict"                                | Strict compliance level | P0       |
| UT-VD-02 | Compliance level resolution | "invalid"                               | First enumerated level  | P0       |
| UT-VD-03 | Compliance level resolution | "non-compliant"                         | Non-compliant level     | P1       |
| UT-VD-04 | PSD integrity validation    | Valid constraints                       | Valid result            | P0       |
| UT-VD-05 | PSD integrity validation    | Minimum layers exceeded by fewer actual | Invalid result          | P0       |
| UT-VD-06 | Plan integrity verification | Passing rules                           | Success result box      | P1       |
| UT-VD-07 | Plan integrity verification | Failing rule                            | Error result box        | P1       |

#### 10.3.5 Manifest Generation Capability


| Test ID  | Capability Under Test     | Input Condition | Expected Behavior                     | Priority |
| ---------- | --------------------------- | ----------------- | --------------------------------------- | ---------- |
| UT-OP-01 | Manifest generation       | 2 actions       | Compositor manifest containing layers | P0       |
| UT-OP-02 | Manifest generation       | Custom fps      | Fps applied to total frames           | P1       |
| UT-OP-03 | Manifest persistence      | Valid manifest  | Artifact created at target path       | P0       |
| UT-OP-04 | Script generation         | 2 actions       | Script with 2 action blocks           | P1       |
| UT-OP-05 | Project manifest building | Valid narrative | Project manifest containing layers    | P1       |

### 10.4 Integration Tests


| Test ID | Capabilities                            | Scenario                                   | Expected                                  | Priority |
| --------- | ----------------------------------------- | -------------------------------------------- | ------------------------------------------- | ---------- |
| IT-01   | Classification → Timeline Construction | classify then build timeline               | Timeline action count matches layer count | P0       |
| IT-02   | Narrative → Sequence Planning          | resolve narrative then build sequence plan | Plan segments match chapter count         | P0       |
| IT-03   | Validation → Manifest Generation       | validate then generate manifest            | Manifest produced without errors          | P1       |
| IT-04   | All capabilities                        | Full pipeline mock                         | Timeline with all layers processed        | P0       |
| IT-05   | Orchestrator → Capabilities (DI)       | wire and parse PSD                         | Layers classified and returned            | P0       |
| IT-06   | Root composition                        | Full dependency resolution                 | All dependencies resolved                 | P1       |

### 10.5 Contract Tests


| Test ID | Protocol            | Verify                             | Priority |
| --------- | --------------------- | ------------------------------------ | ---------- |
| CT-01   | PSD Input Port      | Returns a collection of layer DTOs | P0       |
| CT-02   | PSD Input Port      | Returns document metadata          | P0       |
| CT-03   | PSD Reader Port     | Returns a visual layer             | P0       |
| CT-04   | Scripting Aggregate | All aggregate operations callable  | P0       |

### 10.6 Test Fixtures

* **Mock Layer Fixture:** provides identifier, name, bounds, opacity, and z-order.
* **Mock Classification Fixture:** provides category, reveal style, and rationale.
* **Mock PSD Documents:** simple (5 layers), complex (50 layers), background-only, and empty variants.

### 10.7 Coverage Targets


| Capability Area                 | Minimum Coverage | Critical Behaviors                         |
| --------------------------------- | ------------------ | -------------------------------------------- |
| Layer classification & analysis | 90%              | classification, action duration resolution |
| Narrative resolution            | 85%              | narrative creation, layer-based planning   |
| Timeline construction           | 85%              | timeline creation, sequence planning       |
| Validation                      | 95%              | compliance resolution, integrity checks    |
| Manifest generation             | 80%              | manifest generation, persistence           |
| Orchestration                   | 90%              | All aggregate operations                   |
| PSD adapter                     | 70%              | document load, metadata retrieval          |
| Surface command                 | 80%              | All command operations                     |

### 10.8 Test Execution

* Run the full scripting suite via the project test runner.
* Run with a coverage report to produce an HTML summary.
* Run a single suite by targeting its module.
* Run P0-only tests by filtering on the priority marker.
* Run integration suites separately from unit suites.

### 10.9 CI Integration


| Stage             | Gate             | Threshold |
| ------------------- | ------------------ | ----------- |
| Architecture lint | 0 AES violations | Must pass |
| Type check        | 0 type errors    | Must pass |
| Unit tests (P0)   | 100% pass        | Must pass |
| Integration tests | 100% pass        | Must pass |
| Coverage          | ≥ 80%           | Must pass |

## See Also


| Document                           | Role                                                                    |
| ------------------------------------ | ------------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Capability pipeline, World-Camera-Viewport model, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, orphan detection (AES501-506)    |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                          |
