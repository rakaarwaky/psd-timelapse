# Scripting Module - FRD (AES Compliant)

## 1. Metadata
- **Feature:** PSD Timelapse Scripting Module
- **Version:** 3.0
- **Status:** In Review

---

## 2. Purpose

Scripting module mengubah PSD file menjadi animation plan. Input: PSD file. Output: AnimationPlan untuk animator module.

---

## 3. Layer Structure

### Taxonomy (6 files)
| File | Suffix | Purpose |
|------|--------|---------|
| `taxonomy_scripting_vo.py` | `_vo` | Value objects: PsdFilePathVO, TimelineConfigVO, etc |
| `taxonomy_scripting_entity.py` | `_entity` | Entities: ScriptingJob with ID |
| `taxonomy_scripting_error.py` | `_error` | Errors: PsdReadError, ValidationError |
| `taxonomy_scripting_event.py` | `_event` | Events: ScriptingStarted, ScriptingCompleted |
| `taxonomy_scripting_constant.py` | `_constant` | Constants: MAX_LAYERS, DEFAULT_FPS |
| `taxonomy_layer_vo.py` | `_vo` | Layer value objects |

### Contract (3 files)
| File | Suffix | Purpose |
|------|--------|---------|
| `contract_psd_reader_port.py` | `_port` | Outbound: PSD file reading interface |
| `contract_scripting_protocol.py` | `_protocol` | Inbound: Analysis, Classification, Timeline protocols |
| `contract_scripting_aggregate.py` | `_aggregate` | Facade: Exposes orchestrator to surface |

### Capabilities (flexible suffix, avoid forbidden)
| File | Purpose |
|------|---------|
| `capabilities_layer_classifier.py` | Classify layers by type |
| `capabilities_layer_analyzer.py` | Analyze layer properties |
| `capabilities_narrative_planner.py` | Plan design narrative |
| `capabilities_timeline_generator.py` | Generate timeline |
| `capabilities_duration.py` | Calculate durations |
| `capabilities_layer_analysis.py` | Layer property analysis |
| `capabilities_manifest.py` | Generate manifest |

### Infrastructure (flexible suffix, avoid forbidden)
| File | Purpose |
|------|---------|
| `infrastructure_psd_tools_adapter.py` | PSD reader implementation |

### Agent (1 file only)
| File | Purpose |
|------|---------|
| `agent_scripting_orchestrator.py` | Coordinates all capabilities |

### Surface (1 file)
| File | Purpose |
|------|---------|
| `surface_scripting_command.py` | CLI entry point |

### Root (1 file)
| File | Purpose |
|------|---------|
| `root_scripting_container.py` | DI wiring |

---

## 4. Import Rules (AES201)

```
taxonomy_*     → taxonomy_* only
contract_*     → taxonomy_*, contract_*
capabilities_* → taxonomy_*, contract_*
infrastructure_* → taxonomy_*, contract_*
agent_*        → taxonomy_*, contract_aggregate_*, contract_port_*, contract_protocol_*
surface_*      → taxonomy_*, contract_aggregate_*
root_*         → ALL layers
```

---

## 5. Functional Requirements

### 5.1 PSD Reading
- FR 1.1: Read PSD file via PsdReaderPort
- FR 1.2: Extract layer hierarchy
- FR 1.3: Return LayerEntity list

### 5.2 Classification
- FR 2.1: Classify each layer (Background, Subject, Overlay, Text)
- FR 2.2: Assign reveal style (Brush, Drag, Fade, None)

### 5.3 Timeline
- FR 3.1: Calculate duration per layer
- FR 3.2: Generate start_time per action
- FR 3.3: Create AnimationPlan output

### 5.4 Manifest
- FR 4.1: Generate CompositorManifest from timeline
- FR 4.2: Save to JSON file

---

## 6. Output Contract

**Scripting → Animator:**
- `AnimationPlan` (contains timeline, actions, layer info)

**Scripting → Rendering:**
- `CompositorManifest` (layer sequence, timing)

---

## 7. DI Wiring (root_scripting_container.py)

```python
class ScriptingContainer:
    def __init__(self):
        # Infrastructure
        self._psd_reader = PsdToolsAdapter()
        
        # Capabilities
        self._classifier = LayerClassifier()
        self._analyzer = LayerAnalyzer()
        self._planner = NarrativePlanner()
        self._timeline = TimelineGenerator()
        
        # Agent
        self._orchestrator = ScriptingOrchestrator(
            classifier=self._classifier,
            analyzer=self._analyzer,
            planner=self._planner,
            timeline=self._timeline,
        )
        
        # Surface
        self._command = ScriptingCommand(self._orchestrator)
```

---

## 8. Forbidden Actions

Scripting module SHALL NOT:
- Execute GPU/CPU rendering
- Manage render loop
- Composite layers into frames
- Generate motion paths
- Write video files

---

*FRD v3.0 · AES Compliant · Scripting Module*
