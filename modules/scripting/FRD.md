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

---

## 10. Testing Strategy

### 10.1 Test Architecture

```
modules/scripting/
├── src/                    # Production code
└── tests/                  # Test root
    ├── unit/               # Isolated function tests
    ├── integration/        # Cross-layer interaction tests
    ├── contract/           # Protocol/port compliance tests
    └── fixtures/           # Mock PSD files, test data
```

### 10.2 Test Pyramid

| Layer | Scope | Count Target | Tools |
|-------|-------|--------------|-------|
| **Unit** | Single function/class | 70% of total | pytest |
| **Integration** | 2-3 modules interaction | 20% of total | pytest + fixtures |
| **Contract** | Protocol compliance | 10% of total | pytest + ABC check |
| **E2E** | Full pipeline (PSD→Timeline) | Critical paths only | pytest + real PSD |

### 10.3 Unit Tests

#### 10.3.1 Capabilities Layer Pipeline

| Test ID | Function | Input | Expected Output | Priority |
|---------|----------|-------|-----------------|----------|
| UT-LP-01 | `classify_layer()` | Layer z=0, coverage >80% | category="BACKGROUND", reveal_style=NONE | P0 |
| UT-LP-02 | `classify_layer()` | Horizontal layer (w/h > 2) | reveal_style=BRUSH | P0 |
| UT-LP-03 | `classify_layer()` | Vertical layer (h/w > 2) | reveal_style=BRUSH | P0 |
| UT-LP-04 | `classify_layer()` | Standard layer | reveal_style=DRAG | P0 |
| UT-LP-05 | `get_duration_for_action()` | DRAG | DRAG_DURATION | P1 |
| UT-LP-06 | `get_duration_for_action()` | BRUSH | BRUSH_DURATION | P1 |
| UT-LP-07 | `get_duration_for_action()` | FADE | FADE_DURATION | P1 |
| UT-LP-08 | `get_alternating_action_type()` | idx=0 | BRUSH | P1 |
| UT-LP-09 | `get_alternating_action_type()` | idx=1 | DRAG | P1 |
| UT-LP-10 | `get_path_direction()` | HORIZONTAL + DRAG | VERTICAL | P1 |
| UT-LP-11 | `calculate_start_time()` | PARALLEL | intro_duration | P1 |
| UT-LP-12 | `calculate_start_time()` | STAGGERED | current_time | P1 |

#### 10.3.2 Capabilities Narrative Pipeline

| Test ID | Function | Input | Expected Output | Priority |
|---------|----------|-------|-----------------|----------|
| UT-NP-01 | `resolve_legacy_narrative_mode()` | SimulationMode.ORGANIC_SESSION | Same value | P0 |
| UT-NP-02 | `resolve_legacy_narrative_mode()` | "organic" | ORGANIC_SESSION | P0 |
| UT-NP-03 | `resolve_legacy_narrative_mode()` | "unknown" | METHODICAL_CONSTRUCTION | P0 |
| UT-NP-04 | `resolve_legacy_narrative_mode()` | 123 | METHODICAL_CONSTRUCTION | P1 |
| UT-NP-05 | `create_narrative()` | 5 layers | chapter_count=1 | P0 |
| UT-NP-06 | `create_narrative()` | 25 layers, diversity>3 | perspective=TECHNICAL | P1 |
| UT-NP-07 | `create_narrative()` | 3 layers | perspective=BUSINESS | P1 |
| UT-NP-08 | `_estimate_raw_duration()` | 10 standard layers | total >= 10 × DEFAULT_ACTION_DURATION | P1 |
| UT-NP-09 | `_generate_tags()` | 35 layers | "complexity:high" in tags | P1 |
| UT-NP-10 | `_generate_tags()` | MODE=LINEAR_TIMELAPSE | "mode:linear_timelapse" in tags | P1 |

#### 10.3.3 Capabilities Timeline Pipeline

| Test ID | Function | Input | Expected Output | Priority |
|---------|----------|-------|-----------------|----------|
| UT-TP-01 | `create_timeline()` | 3 layers, STAGGERED | 3 actions, non-overlapping | P0 |
| UT-TP-02 | `create_timeline()` | 3 layers, PARALLEL | 3 actions, same start_time | P0 |
| UT-TP-03 | `create_timeline()` | empty layers | TimelineEntity with 0 actions | P1 |
| UT-TP-04 | `plan_smart_timeline()` | 5 layers | timeline with actions | P1 |
| UT-TP-05 | `plan_smart_timeline()` | exclude_bottom_layer=True | 4 actions | P1 |
| UT-TP-06 | `build_sequence_plan()` | valid narrative | plan with segments | P1 |
| UT-TP-07 | `build_sequence_plan()` | 0 total_frames | total_frames = fps | P2 |

#### 10.3.4 Capabilities Validation

| Test ID | Function | Input | Expected Output | Priority |
|---------|----------|-------|-----------------|----------|
| UT-VD-01 | `resolve_compliance_level()` | "strict" | PsdComplianceLevel.STRICT | P0 |
| UT-VD-02 | `resolve_compliance_level()` | "invalid" | First enum value | P0 |
| UT-VD-03 | `resolve_compliance_level()` | "NON-COMPLIANT" | NON_COMPLIANT | P1 |
| UT-VD-04 | `validate_psd_integrity()` | valid constraints | is_valid=True | P0 |
| UT-VD-05 | `validate_psd_integrity()` | min_layers > actual | is_valid=False | P0 |
| UT-VD-06 | `verify_plan_integrity()` | passing rules | ResultBox(Ok) | P1 |
| UT-VD-07 | `verify_plan_integrity()` | failing rule | ResultBox(Err) | P1 |

#### 10.3.5 Capabilities Output Pipeline

| Test ID | Function | Input | Expected Output | Priority |
|---------|----------|-------|-----------------|----------|
| UT-OP-01 | `generate_manifest()` | 2 actions | CompositorManifest with layers | P0 |
| UT-OP-02 | `generate_manifest()` | custom fps | fps applied to total_frames | P1 |
| UT-OP-03 | `save_manifest()` | valid manifest | file created at path | P0 |
| UT-OP-04 | `generate_python_script()` | 2 actions | script with 2 action blocks | P1 |
| UT-OP-05 | `build_project_manifest()` | valid narrative | ProjectManifest with layers | P1 |
| UT-OP-06 | `enrich_segment_animation()` | segment + frames | AnimationPlan returned | P1 |
| UT-OP-07 | `track_layer_changes()` | change data | ChangeEntry with details | P2 |

### 10.4 Integration Tests

| Test ID | Components | Scenario | Expected | Priority |
|---------|-----------|----------|----------|----------|
| IT-01 | layer_pipeline + timeline_pipeline | classify → create_timeline | Timeline has correct action count | P0 |
| IT-02 | narrative_pipeline + timeline_pipeline | create_narrative → build_sequence_plan | Plan has segments matching chapters | P0 |
| IT-03 | validation + output_pipeline | validate → generate_manifest | Manifest created without errors | P1 |
| IT-04 | all capabilities | Full pipeline mock | Timeline with all layers processed | P0 |
| IT-05 | agent + capabilities (via DI) | wire + parse_psd | Layers classified and returned | P0 |
| IT-06 | root_container | Full DI resolution | All dependencies resolved | P1 |

### 10.5 Contract Tests

| Test ID | Protocol | Verify | Priority |
|---------|----------|--------|----------|
| CT-01 | PsdInputPort | load_psd() returns List[PsdLayerDTO] | P0 |
| CT-02 | PsdInputPort | get_psd_info() returns Dict | P0 |
| CT-03 | PsdReaderPort | open() returns VisualLayer | P0 |
| CT-04 | ScriptingAggregate | All 6 methods callable | P0 |

### 10.6 Test Fixtures

#### Mock PSD Layer

```python
@pytest.fixture
def mock_visual_layer():
    return VisualLayer(
        layer_id=LayerId("layer_test_001"),
        name=LayerName(value="Test Layer"),
        bounds=Bounds(x=0, y=0, width=800, height=600),
        opacity=Opacity(255),
        z_layer=ZLayer(1),
    )
```

#### Mock Classification Result

```python
@pytest.fixture
def mock_classification():
    return ClassificationResult(
        category="Test",
        reveal_style=RevealStyle.DRAG,
        reason="Test layer",
    )
```

#### Mock PSD File

```
tests/fixtures/
├── simple_5layers.psd       # Basic test case
├── complex_50layers.psd     # Performance test
├── background_only.psd      # Edge case: all background
└── empty.psd                # Edge case: 0 layers
```

### 10.7 Coverage Targets

| Module | Minimum Coverage | Critical Paths |
|--------|------------------|----------------|
| capabilities_layer_pipeline | 90% | classify_layer, get_duration_for_action |
| capabilities_narrative_pipeline | 85% | create_narrative, plan_narrative_from_layers |
| capabilities_timeline_pipeline | 85% | create_timeline, build_sequence_plan |
| capabilities_validation | 95% | resolve_compliance_level, validate_psd_integrity |
| capabilities_output_pipeline | 80% | generate_manifest, save_manifest |
| agent_scripting_orchestrator | 90% | All aggregate methods |
| infrastructure_psdtools_adapter | 70% | load_psd, get_psd_info |
| surface_scripting_command | 80% | All command methods |

### 10.8 Test Execution

```bash
# Run all scripting tests
cd modules/scripting && pytest

# Run with coverage
cd modules/scripting && pytest --cov=src --cov-report=html

# Run specific test file
cd modules/scripting && pytest tests/unit/test_layer_pipeline.py

# Run P0 tests only
cd modules/scripting && pytest -m "p0"

# Run integration tests
cd modules/scripting && pytest tests/integration/
```

### 10.9 CI Integration

| Stage | Command | Gate |
|-------|---------|------|
| Lint | `lint-arwaky-cli scan modules/scripting` | 0 violations |
| Type Check | `mypy modules/scripting/src/` | 0 errors |
| Unit Tests | `pytest tests/unit/ -m "p0"` | 100% pass |
| Integration | `pytest tests/integration/` | 100% pass |
| Coverage | `pytest --cov=src --cov-fail-under=80` | ≥ 80% |

## See Also

| Document                          | Role                                                                    |
| --------------------------------- | ----------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Capability pipeline, World-Camera-Viewport model, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, orphan detection (AES501-506)    |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                          |
