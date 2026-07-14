# Compositor Module — Feature Requirements Document

**Status:** Cleaned (AES303 compliant, 14 files)
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Compositor module assembles animation states into frame buffers. It handles layer blending, opacity, cursor overlays, and visual effects.

### 1.2 Responsibilities

* Coordinate mapping (world, camera, viewport)
* Composite layers with blend modes
* Apply opacity and visibility
* Render cursor overlays (brush/drag)
* Apply viewport transforms
* Generate RGBA frame buffers (in-memory)

### 1.3 Ownership Boundaries

| Action                | Owner          |
| :---------------------- | :--------------- |
| PSD analysis          | scripting      |
| Motion paths          | animator       |
| **Layer compositing** | **compositor** |
| Video encoding        | rendering      |
| File I/O              | system         |

---

## 2. Functional Requirements

### 2.1 Coordinate System

* FR 1.1: Map world coordinates to camera coordinates
* FR 1.2: Map camera coordinates to viewport coordinates

### 2.2 Layer Compositing

* FR 2.1: Apply blend modes (Normal, Multiply, Screen, Overlay)
* FR 2.2: Handle layer opacity
* FR 2.3: Manage z-ordering

### 2.3 Frame Assembly

* FR 3.1: Compose layers into RGBA frame buffer
* FR 3.2: Apply cursor overlay (brush/drag cursor)
* FR 3.3: Apply UI overlay

### 2.4 Viewport

* FR 4.1: Handle camera-to-viewport transforms
* FR 4.2: Support multi-resolution output

---

## 3. Output Flow

```
animator-manifest → CompositorAgent → FrameBuffer[] (in-memory PIL Image / numpy array)
                                       ↓
                                   Rendering Module → .mp4
```

---

## 4. Non-Functional Requirements

| ID    | Requirement                       |
| :------ | :---------------------------------- |
| NFR-1 | Composite 1080x1920 frame < 50ms |
| NFR-2 | Support 16 blend modes            |
| NFR-3 | Memory < 2GB for 4K frames        |

---

## 5. Error Handling

| Scenario           | Fallback             |
| :------------------- | :--------------------- |
| Invalid blend mode | Use NORMAL blend     |
| Missing layer data | Skip layer, continue |
| Memory overflow    | Downscale to fit     |

---

## 6. Acceptance Criteria

* AC-1: Every capability uses the correct naming prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 5 layers → Frame Buffer with correct z-ordering
* AC-5: Blend modes produce correct pixel output
* AC-6: Cursor overlay renders at correct position
* AC-7: All functions inside classes (AES303)

---

## 7. File Structure (14 files)

```
compositor/src/
├── agent_compositor_orchestrator.py      ← entry point (agent)
├── capabilities_compositor_module.py     ← FrameCompositor factory
├── capabilities_coordinate_mapper.py     ← FR 1.1/1.2 coordinate transforms
├── capabilities_cursor_data_renderer.py  ← FR 3.2 cursor drawing
├── capabilities_frame_composer.py        ← FR 2.1/2.2/2.3 frame composition
├── capabilities_layer_service.py         ← layer retrieval/caching
├── capabilities_psd_content_composer.py  ← FR 3.1 PSD content composition
├── capabilities_safe_paste.py            ← safe image paste with clipping
├── capabilities_viewport_frame.py        ← FR 4.1/4.2 viewport composition
├── capabilities_visibility.py            ← visibility checks
├── infrastructure_pillow_image.py        ← ImageProcessingPort (Pillow)
├── infrastructure_pillow_modeler.py      ← UI frame orchestrator
├── infrastructure_pillow_ui.py           ← layers panel renderer
└── __init__.py                           ← module exports
```

---

## 8. Testing Strategy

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
