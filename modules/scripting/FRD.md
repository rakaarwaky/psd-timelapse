# Scripting Module — Feature Requirements Document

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


| Action                  | Owner         |
| :------------------------ | :-------------- |
| PSD analysis & timeline | **scripting** |
| Bezier motion paths     | animator      |
| Layer compositing       | compositor    |
| Video encoding          | rendering     |
| Manifest persistence    | system        |

## 2. Functional Requirements

### 2.1 PSD Analysis

* FR 1.1: Parse PSD via Reader Port, extract Document
* FR 1.2: Validate integrity (>0 layers, valid structure)
* FR 1.3: Calculate Complexity Score per layer (area ratio)
* FR 1.4: Classify layers by geometry:
  * Background (z=0) → NONE
  * Animation Type → BRUSH or DRAG
  * Animation Motion  → Horizontal / Vertical

### 2.2 Layer Duration

* FR 2.1: Duration = MIN_DURATION + (area_ratio × (MAX_DURATION - MIN_DURATION))
* FR 2.2: area_ratio = layer_area / canvas_area
* FR 2.3: Single source of truth: `LayerPipeline.calculate_duration()`

### 2.3 Timeline Generation

* FR 3.1: Create timeline with sequenced actions per layer
* FR 3.2: Support STAGGERED and PARALLEL sequencing strategies
* FR 3.3: Assign reveal style from classification result
* FR 3.4: Calculate start time based on strategy

---

## 3. Output Flow

```
parse_psd → validate_psd → classify_layers → generate_timeline → generate_manifest
```

## 4. Non-Functional Requirements


| ID    | Requirement                                 |
| :------ | :-------------------------------------------- |
| NFR-1 | 100MB PSD (50 layers) analysis < 5 seconds  |
| NFR-2 | Support up to 500 layers                    |
| NFR-3 | Peak memory < 2GB                           |
| NFR-4 | Capabilities layer: zero side-effects       |
| NFR-5 | XDG Base Directory Specification compliance |

### XDG Paths (Linux):


| Type   | Path                            | Purpose                |
| -------- | --------------------------------- | ------------------------ |
| Config | `~/.config/psd-timelapse/`      | Configuration files    |
| Data   | `~/.local/share/psd-timelapse/` | Manifest, output files |
| Cache  | `~/.cache/psd-timelapse/`       | Temporary cache        |
| State  | `~/.local/state/psd-timelapse/` | Logs, state files      |

### Default Output Locations:


| File     | Path                                                                        |
| ---------- | ----------------------------------------------------------------------------- |
| Manifest | `~/.local/share/psd-timelapse/manifest/scripting-manifest-<timestamp>.json` |
| Video    | `~/.local/share/psd-timelapse/output/video.mp4`                             |

---

## 5. Error Handling


| Scenario            | Fallback                         |
| :-------------------- | :--------------------------------- |
| Invalid/corrupt PSD | Halt, propagate error to surface |
| 0 layers            | Return empty Timeline            |
| Invalid layer data  | Skip layer, continue processing  |

---

## 6. Acceptance Criteria

* AC-1: Every capability uses the correct naming prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 5-layer PSD → Timeline with 5 actions
* AC-5: Duration calculation uses single source (LayerPipeline.calculate_duration)
* AC-6: Agent contains zero computation logic
* AC-7: Root composition resolves all dependencies (no orphans)

---

## 7. Testing Strategy

* **Test suites:**
  * *Unit* — isolated capability behavior.
  * *Integration* — cross-capability interaction.
  * *Contract* — protocol/port compliance.
  * *Fixtures* — reusable test data in conftest.py.

---

## See Also


| Document                           | Role                                       |
| :----------------------------------- | :------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Capability pipeline, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries      |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands             |
