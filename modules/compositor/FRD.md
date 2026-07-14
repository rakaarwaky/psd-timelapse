# Compositor Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Compositor module transforms animation states into final video output. It handles coordinate mapping, layer composition, frame assembly, and video encoding.

### 1.2 Responsibilities

* Map coordinates (world, canvas, camera, viewport)
* Compose layers with blend modes, opacity, z-ordering
* Assemble frames with cursor overlay and UI overlay
* Encode frames to video (H.264/H.265)

### 1.3 Ownership Boundaries


| Action              | Owner          |
| :-------------------- | :--------------- |
| PSD analysis        | scripting      |
| Motion paths        | animator       |
| **All compositing** | **compositor** |
| File I/O            | system         |

---

## 2. Functional Requirements

### 2.1 Coordinate Mapping

* FR 1.1: Map world coordinates to canvas coordinates
* FR 1.2: Map canvas coordinates to camera coordinates
* FR 1.3: Map camera coordinates to viewport coordinates
* FR 1.4: Support zoom, pan, and multi-resolution output

### 2.2 Layer Composition

* FR 2.1: Apply blend modes (Normal, Multiply, Screen, Overlay)
* FR 2.2: Handle layer opacity
* FR 2.3: Manage z-ordering
* FR 2.4: Apply visibility and layer state

### 2.3 Frame Assembly

* FR 3.1: Compose layers into RGBA frame buffer
* FR 3.2: Apply cursor overlay (brush/drag cursor)
* FR 3.3: Apply UI overlay

### 2.4 Encoding

* FR 4.1: Encode frames via FFmpeg
* FR 4.2: Support H.264/H.265 codecs
* FR 4.3: Report progress during encoding
* FR 4.4: Select GPU/CPU rendering strategy
* FR 4.5: Auto-select strategy based on availability

---

## 3. Output Flow

```
read (scripting+animator)-manifest → CoordinateMapping → LayerComposition → FrameAssembly → Encoding → .mp4
```

---

## 4. Non-Functional Requirements


| ID    | Requirement                      |
| :------ | :--------------------------------- |
| NFR-1 | Composite 1080x1920 frame < 50ms |
| NFR-2 | Support 16 blend modes           |
| NFR-3 | Memory < 2GB for 4K frames       |
| NFR-4 | Render 1000 frames < 5 minutes   |

---

## 5. Error Handling


| Scenario           | Fallback             |
| :------------------- | :--------------------- |
| Invalid blend mode | Use NORMAL blend     |
| Missing layer data | Skip layer, continue |
| Memory overflow    | Downscale to fit     |
| GPU unavailable    | Fallback to CPU      |

---

## 6. Acceptance Criteria

* AC-1: Coordinate transforms produce correct pixel positions
* AC-2: 5 layers → Frame Buffer with correct z-ordering
* AC-3: Blend modes produce correct pixel output
* AC-4: Cursor overlay renders at correct position
* AC-5: 100 frames → Valid MP4 output
* AC-6: Progress events fire during encoding

---

## 7. Testing Strategy

**Test suites:**

* *Integration* — cross-capability interaction.
* *Unit* — isolated capability behavior.
* *Contract* — protocol/port compliance.
* *Fixtures* — reusable test data in conftest.py.

## See Also


| Document                           | Role                                                                 |
| ------------------------------------ | ---------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Compositing pipeline, blend modes, viewport transforms, output specs |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, role rules (AES403/AES404)    |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                       |
