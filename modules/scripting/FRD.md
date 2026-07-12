# Scripting Module — Feature Requirements Document

**Status:** Implemented
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Scripting module acts as the "planning brain" of the PSD Timelapse pipeline. It transforms raw PSD layer data into a structured Animation Plan for downstream modules.

### 1.2 Responsibilities

* Parse PSD layer hierarchy into Domain Models
* Classify layers by geometry (BRUSH, DRAG, NONE)
* Calculate layer duration based on area ratio
* Generate Timeline with Actions
* Validate PSD integrity and plan compliance

### 1.3 Ownership Boundaries

| Action                   | Owner               |
| :----------------------- | :------------------ |
| PSD analysis & timeline  | **scripting**       |
| Bezier motion paths      | animator            |
| Layer compositing        | compositor          |
| Video encoding           | rendering           |
| Manifest persistence     | system              |

---

## 2. Domain Model

*All data types use Value Objects (no primitives in contract signatures per AES402).*

### 2.1 Shared Structures (Cross-Module)

| Structure                 | Attributes                                                             | Used By                         |
| :------------------------ | :--------------------------------------------------------------------- | :------------------------------ |
| **Layer**           | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | animator, compositor, scripting |
| **Bounds**          | `x`, `y`, `width`, `height`                                    | animator, compositor, system    |
| **Document**        | `canvas_width`, `canvas_height`, `layers`                      | all modules                     |
| **Timeline Action** | `layer_id`, `start_time`, `duration`, `reveal_style`           | animator, compositor            |
| **Timeline**        | `fps`, `actions`                                               | animator, rendering             |

### 2.2 Feature-Specific Structures (Scripting Only)

| Structure                       | Attributes                                             | Purpose                      |
| :------------------------------ | :----------------------------------------------------- | :--------------------------- |
| **Complexity Score**        | `value`                                            | Layer complexity (0.0-1.0) |
| **Classified Layer**        | `layer`, `category`, `complexity`                  | Layer with analysis results  |
| **Layer Analysis**          | `layer_id`, `orientation`, `duration`, `area_ratio` | Analysis results            |
| **Classification Result**   | `category`, `reveal_style`, `reason`, `direction`   | Classification output       |

### 2.3 Constants

**Shared:** `BRUSH_DURATION`, `DRAG_DURATION`, `FADE_DURATION`, `DEFAULT_FPS`, `MIN_DURATION`, `MAX_DURATION`

---

## 3. Contracts

### 3.1 Ports (Outbound)

* **PSD Reader Port:** File path → Document structure. Implemented by infrastructure.

### 3.2 Protocols (Inbound)

* **Layer Classifier:** Layer → Classification Result
* **Layer Analyzer:** Layer + Canvas → Layer Analysis
* **Timeline Builder:** Narrative + Classified Layers → Timeline
* **PSD Validator:** Constraints + Spec → Validation Result

### 3.3 Aggregate (Facade)

* **Scripting Aggregate:** File path → Timeline. Hides orchestration from surface.

---

## 4. Functional Requirements

### 4.1 PSD Analysis

* FR 1.1: Parse PSD via Reader Port, extract Document
* FR 1.2: Validate integrity (>0 layers, valid structure)
* FR 1.3: Calculate Complexity Score per layer (area ratio)
* FR 1.4: Classify layers by geometry:
  * Background (z=0, >80% coverage) → NONE
  * Horizontal (w/h > 3) → BRUSH
  * Vertical (h/w > 3) → BRUSH
  * Standard → DRAG

### 4.2 Layer Duration

* FR 2.1: Duration = MIN_DURATION + (area_ratio × (MAX_DURATION - MIN_DURATION))
* FR 2.2: area_ratio = layer_area / canvas_area
* FR 2.3: Single source of truth: `LayerPipeline.calculate_duration()`

### 4.3 Timeline Generation

* FR 3.1: Create timeline with sequenced actions per layer
* FR 3.2: Support STAGGERED and PARALLEL sequencing strategies
* FR 3.3: Assign reveal style from classification result
* FR 3.4: Calculate start time based on strategy

### 4.4 Validation

* FR 4.1: Resolve compliance level (STRICT, NON_COMPLIANT)
* FR 4.2: Validate PSD integrity against constraints
* FR 4.3: Verify plan integrity against validation rules
* FR 4.4: Generate module health report

---

## 5. Output Flow

```
PSD File → Scripting → Timeline → Animator → Compositor → Rendering
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)

* Pattern: `[layer]_[concept]_[suffix]`
* Capabilities/Infrastructure: flexible suffix
* Agent: `_orchestrator` only
* Surface: `_command`, `_controller`, etc.
* Root: `_container`, `_entry`

### 6.2 Imports (AES201)

```
taxonomy_*       → taxonomy_* only
contract_*       → taxonomy_*, contract_*
capabilities_*   → taxonomy_*, contract_*
infrastructure_* → taxonomy_*, contract_*
agent_*          → taxonomy_*, contract_aggregate/port/protocol
surface_*        → taxonomy_*, contract_aggregate_*
root_*           → ALL layers
```

### 6.3 Roles

* **Taxonomy:** Pure models, no logic (AES401)
* **Contract:** Interfaces use VO types, no primitives (AES402)
* **Capabilities:** Implement protocols, no I/O (AES403)
* **Infrastructure:** Implement ports, no business logic (AES404)
* **Agent:** Coordinate 2+ capabilities, no computation (AES405)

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

| Scenario             | Fallback                          |
| :------------------- | :-------------------------------- |
| Invalid/corrupt PSD  | Halt, propagate error to surface  |
| 0 layers             | Return empty Timeline             |
| Invalid layer data   | Skip layer, continue processing   |

---

## 9. Acceptance Criteria

* AC-1: Every capability uses the correct naming prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 5-layer PSD → Timeline with 5 actions
* AC-5: Duration calculation uses single source (LayerPipeline.calculate_duration)
* AC-6: Agent contains zero computation logic
* AC-7: Root composition resolves all dependencies (no orphans)

---

## 10. Testing Strategy

### 10.1 Test Architecture

* **Production code:** capability implementations (pure logic, no I/O).
* **Test suites:**
  * *Unit* — isolated capability behavior.
  * *Integration* — cross-capability interaction.
  * *Contract* — protocol/port compliance.
  * *Fixtures* — reusable test data in conftest.py.

### 10.2 Test Pyramid

| Layer           | Scope                         | Count Target | Tools              |
| :-------------- | :---------------------------- | :----------- | :----------------- |
| **Unit**        | Single capability             | 70%          | pytest             |
| **Integration** | 2-3 capability interaction    | 20%          | pytest + fixtures  |
| **Contract**    | Protocol compliance           | 10%          | pytest + ABC check |

### 10.3 Unit Tests

#### 10.3.1 Layer Classification

| Test ID  | Input Condition                | Expected Behavior   | Priority |
| :------- | :----------------------------- | :------------------ | :------- |
| UT-LP-01 | Background layer (z=0, >80%)   | Reveal NONE         | P0       |
| UT-LP-02 | Horizontal layer (w/h > 3)     | Reveal BRUSH        | P0       |
| UT-LP-03 | Vertical layer (h/w > 3)       | Reveal BRUSH        | P0       |
| UT-LP-04 | Standard layer                 | Reveal DRAG         | P0       |

#### 10.3.2 Layer Duration

| Test ID  | Input Condition    | Expected Behavior                    | Priority |
| :------- | :----------------- | :----------------------------------- | :------- |
| UT-LD-01 | Small layer        | Duration = MIN_DURATION              | P0       |
| UT-LD-02 | Large layer        | Duration = MAX_DURATION              | P0       |
| UT-LD-03 | Medium layer       | MIN < duration < MAX                 | P1       |

#### 10.3.3 Timeline Construction

| Test ID  | Input Condition | Expected Behavior            | Priority |
| :------- | :-------------- | :--------------------------- | :------- |
| UT-TP-01 | 3 layers, STAGGERED | 3 actions, non-overlapping | P0       |
| UT-TP-02 | 3 layers, PARALLEL  | 3 actions, shared start   | P0       |
| UT-TP-03 | Empty layer set     | Timeline with 0 actions    | P1       |

#### 10.3.4 Validation

| Test ID  | Input Condition       | Expected Behavior  | Priority |
| :------- | :-------------------- | :----------------- | :------- |
| UT-VD-01 | "strict"              | STRICT level       | P0       |
| UT-VD-02 | "invalid"             | Fallback to first  | P0       |
| UT-VD-03 | "non-compliant"       | NON_COMPLIANT      | P1       |

### 10.4 Integration Tests

| Test ID | Scenario                          | Expected                       | Priority |
| :------ | :-------------------------------- | :----------------------------- | :------- |
| IT-01   | Classify → Build Timeline         | Actions match layer count      | P0       |
| IT-02   | Full pipeline mock                | Timeline with all layers       | P0       |
| IT-03   | Orchestrator DI wiring            | All dependencies resolved      | P0       |
| IT-04   | Container composition             | All properties not None        | P1       |

### 10.5 Contract Tests

| Test ID | Protocol            | Verify                            | Priority |
| :------ | :------------------ | :-------------------------------- | :------- |
| CT-01   | LayerPipelineProtocol    | All methods exist                 | P0       |
| CT-02   | TimelineBuilderProtocol  | All methods exist                 | P0       |
| CT-03   | PsdValidatorProtocol     | All methods exist                 | P0       |
| CT-04   | ScriptingAggregate       | All aggregate operations callable | P0       |

### 10.6 Test Fixtures

Located in `tests/conftest.py`:

* **VisualLayer fixtures:** `visual_layer`, `background_layer`, `hidden_layer`, `horizontal_layer`, `vertical_layer`, `five_layers`
* **Classification fixtures:** `classification_result_brush`, `classification_result_drag`, `classified_layer`, `classified_layers`
* **Narrative fixtures:** `simple_narrative`, `climax_narrative`
* **Timeline fixtures:** `empty_timeline`, `simple_timeline`, `three_action_timeline`
* **Config fixtures:** `default_config`, `custom_config`, `psd_file_path`, `project_key`

### 10.7 Coverage Targets

| Capability Area           | Minimum Coverage | Critical Behaviors                    |
| :------------------------ | :--------------- | :------------------------------------ |
| Layer classification      | 90%              | classification logic                  |
| Layer duration            | 90%              | duration calculation                  |
| Timeline construction     | 85%              | timeline creation, sequencing         |
| Validation                | 85%              | compliance resolution, integrity      |
| Orchestration             | 80%              | aggregate operations                  |
| PSD adapter               | 70%              | document load, metadata               |

### 10.8 Test Execution

```bash
# Full test suite
pytest modules/scripting/tests/ -v

# With coverage
pytest modules/scripting/tests/ --cov=modules.scripting.src

# Unit tests only
pytest modules/scripting/tests/unit/ -v

# Contract tests only
pytest modules/scripting/tests/contract/ -v

# Integration tests only
pytest modules/scripting/tests/integration/ -v
```

### 10.9 CI Integration

| Stage             | Gate             | Threshold |
| :---------------- | :--------------- | :-------- |
| Architecture lint | 0 AES violations | Must pass |
| Unit tests        | 100% pass        | Must pass |
| Integration tests | 100% pass        | Must pass |
| Coverage          | ≥ 80%            | Must pass |

---

## See Also

| Document                          | Role                                                              |
| :-------------------------------- | :---------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Capability pipeline, output specifications                    |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries                          |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                 |
