# Compositor Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context
The Compositor module assembles animation states into frame buffers. It handles layer blending, opacity, and visual effects.

### 1.2 Responsibilities
*   Composite layers with blend modes
*   Apply opacity and visibility
*   Render cursor overlays (brush/drag)
*   Apply viewport transforms
*   Generate RGBA frame buffers

### 1.3 Ownership Boundaries

| Action | Owner |
| :--- | :--- |
| PSD analysis | scripting |
| Motion paths | animator |
| **Layer compositing** | **compositor** |
| Video encoding | rendering |
| File I/O | system |

---

## 2. Domain Model

### 2.1 Shared Structures (Cross-Module)

| Structure | Attributes | Used By |
| :--- | :--- | :--- |
| **Layer** | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | all |
| **Animation State** | `layer_id`, `keyframes`, `path` | animator, compositor |
| **Timeline** | `total_duration`, `fps`, `actions` | animator, rendering |

### 2.2 Feature-Specific Structures (Compositor Only)

| Structure | Attributes | Purpose |
| :--- | :--- | :--- |
| **Frame Buffer** | `pixels`, `width`, `height`, `format` | RGBA pixel data |
| **Blend Mode** | `type`, `opacity` | Layer blending configuration |
| **Cursor State** | `position`, `type`, `size` | Brush/drag cursor render |
| **Viewport** | `x`, `y`, `width`, `height`, `zoom` | Output frame region |

### 2.3 Constants

**Shared:** `BRUSH`, `DRAG`, `FADE`

**Feature-specific:** `NORMAL`, `MULTIPLY`, `SCREEN`, `OVERLAY`, `ADD`, `SUBTRACT`

---

## 3. Contracts

### 3.1 Ports (Outbound)
*   **Image Processing Port:** Apply pixel operations. Implemented by infrastructure.

### 3.2 Protocols (Inbound)
*   **Layer Compositor:** Layers + State → Frame Buffer
*   **Cursor Renderer:** Cursor State → Overlay Image
*   **Viewport Transform:** Frame + Camera → Viewport Frame

### 3.3 Aggregate (Facade)
*   **Compositor Aggregate:** Animation States → Frame Buffer

---

## 4. Functional Requirements

### 4.1 Layer Compositing
*   FR 1.1: Apply blend modes (Normal, Multiply, Screen, Overlay)
*   FR 1.2: Handle layer opacity
*   FR 1.3: Manage z-ordering

### 4.2 Frame Assembly
*   FR 2.1: Compose layers into RGBA frame buffer
*   FR 2.2: Apply cursor overlay (brush/drag cursor)
*   FR 2.3: Apply UI overlay

### 4.3 Viewport
*   FR 3.1: Handle camera-to-viewport transforms
*   FR 3.2: Support multi-resolution output

---

## 5. Output Flow

```
Compositor → FrameBuffer → Rendering → Video
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)
*   Pattern: `[layer]_[concept]_[suffix]`
*   Capabilities/Infrastructure: flexible suffix (avoid forbidden list)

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

---

## 7. Non-Functional Requirements

| ID | Requirement |
| :--- | :--- |
| NFR-1 | Composite 1920x1080 frame < 50ms |
| NFR-2 | Support 16 blend modes |
| NFR-3 | Memory < 2GB for 4K frames |

---

## 8. Error Handling

| Scenario | Fallback |
| :--- | :--- |
| Invalid blend mode | Use NORMAL blend |
| Missing layer data | Skip layer, continue |
| Memory overflow | Downscale to fit |

---

## 9. Acceptance Criteria

*   AC-1: Each layer has at least one file with correct prefix
*   AC-2: Zero forbidden suffixes in capabilities/infrastructure
*   AC-3: Zero cross-layer import violations
*   AC-4: 5 layers → Frame Buffer with correct z-ordering
*   AC-5: Blend modes produce correct pixel output
*   AC-6: Cursor overlay renders at correct position

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Compositing pipeline, blend modes, viewport transforms, output specs |
| [RULES_AES.md](RULES_AES.md) | Naming conventions, import boundaries, role rules (AES403/AES404) |
| [AGENTS.md](AGENTS.md) | Module paths, testing commands |
