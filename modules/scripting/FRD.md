# Scripting Module - Feature Requirements Document (FRD)

## 1. Metadata
*   **Feature Name:** PSD Timelapse Scripting Module
*   **Document Version:** 1.0
*   **Author:** MiMoCode Agent
*   **Status:** Draft
*   **Related PRD:** PRD.md

---

## 2. Overview

### Context
Scripting module bertanggung jawab untuk **analisis PSD** dan **perencanaan timeline**. Module ini mengubah data mentah PSD menjadi rencana animasi yang terstruktur.

### Goals
- Analisis struktur layer PSD
- Klasifikasi layer berdasarkan jenis dan fungsi
- Perencanaan narrative dan timeline
- Generate manifest untuk downstream modules

### Non-Goals (Out of Scope)
- Rendering frame (tugas rendering module)
- Kompositing layer (tugas compositor module)
- Animasi motion path (tugas animator module)
- GPU/CPU execution (tugas rendering module)

---

## 3. Functional Requirements

### 3.1. PSD Analysis
*   **FR 1.1:** System shall parse PSD file dan extract layer hierarchy
*   **FR 1.2:** System shall classify setiap layer (Background, Subject, Overlay, Text, Sketch)
*   **FR 1.3:** System shall analyze layer properties (bounds, opacity, visibility, z-index)
*   **FR 1.4:** System shall validate PSD integrity (min layers, required structures)

### 3.2. Narrative Planning
*   **FR 2.1:** System shall create design narrative dari layer analysis
*   **FR 2.2:** System shall assign reveal style per layer (Brush, Drag, Fade, None)
*   **FR 2.3:** System shall determine layer sequencing (staggered, parallel)
*   **FR 2.4:** System shall calculate duration per layer berdasarkan complexity

### 3.3. Timeline Generation
*   **FR 3.1:** System shall generate timeline dengan start_time dan duration per action
*   **FR 3.2:** System shall handle camera planning (pan, zoom transitions)
*   **FR 3.3:** System shall calculate frame rate dan total frames
*   **FR 3.4:** System shall generate smart timeline dengan alternating animations

### 3.4. Manifest Generation
*   **FR 4.1:** System shall generate compositor manifest dari timeline
*   **FR 4.2:** System shall persist manifest ke file (JSON)
*   **FR 4.3:** System shall include layer sequence, timing, dan action parameters

---

## 4. Module Boundaries (What NOT to do)

### Scripting Module SHALL NOT:
*   **FR 5.1:** Execute GPU rendering (tugas rendering module)
*   **FR 5.2:** Execute CPU rendering (tugas rendering module)
*   **FR 5.3:** Manage render loop (tugas rendering module)
*   **FR 5.4:** Composite layers into frames (tugas compositor module)
*   **FR 5.5:** Generate motion paths (tugas animator module)
*   **FR 5.6:** Interpolate keyframes (tugas animator module)
*   **FR 5.7:** Write video files (tugas rendering module)

---

## 5. Edge Cases & Error Handling

*   **Scenario 1: PSD file corrupt atau tidak valid**
    *   *Handling:* Return PsdValidationResult dengan is_valid=False dan error details

*   **Scenario 2: Layer count < minimum required**
    *   *Handling:* Return validation error, jangan proceed ke planning

*   **Scenario 3: Tidak ada animatable layers**
    *   *Handling:* Generate empty timeline dengan duration 0

---

## 6. Technical Architecture

### Dependencies
*   **taxonomy/**: LayerEntity, AnimationPlan, TimelineEntity, dll
*   **contract/**: Ports dan Protocols untuk PSD input
*   **infrastructure/**: PSD file reader adapter (psd-tools)

### Output
*   AnimationPlan → untuk animator module
*   Timeline → untuk compositor module
*   Manifest → untuk rendering module

---

## 7. Current File Audit

### Files yang BENAR (di scripting module):
| File | Responsibility |
|------|----------------|
| `taxonomy_scripting_vo.py` | Value objects |
| `taxonomy_scripting_error.py` | Error types |
| `taxonomy_scripting_event.py` | Events |
| `taxonomy_scripting_constant.py` | Constants |
| `contract_scripting_protocol.py` | Protocols |
| `contract_layer_classifier_protocol.py` | Classifier protocol |
| `capabilities_layer_classifier.py` | Layer classification |
| `capabilities_layer_analyzer.py` | Layer analysis |
| `capabilities_timeline_generator.py` | Timeline generation |
| `capabilities_narrative_planner.py` | Narrative planning |
| `capabilities_duration.py` | Duration calculation |
| `capabilities_layer_analysis.py` | Layer properties analysis |
| `infrastructure_psd_tools_adapter.py` | PSD file reader |

### Files yang SALAH (tidak seharusnya di scripting):
| File | Seharusnya di | Reason |
|------|---------------|--------|
| `agent_gpu_render_orchestrator.py` | rendering module | GPU rendering |
| `agent_render_orchestrator.py` | rendering module | Render orchestration |
| `agent_render_loop_orchestrator.py` | rendering module | Render loop |
| `agent_infra_orchestrator.py` | rendering module | Infra validation |
| `infrastructure_manifest_writer.py` | rendering module | File I/O untuk output |
| `capabilities_script_generator.py` | ??? | Perlu audit |
| `capabilities_scripting_enrichment.py` | ??? | Perlu audit |

---

*FRD v1.0 · PSD Timelapse Scripting Module · AES Architecture*
