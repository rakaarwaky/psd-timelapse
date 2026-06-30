# Rendering Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context
The Rendering module converts frame buffers into video output. It handles render loop execution, GPU/CPU strategies, and FFmpeg encoding.

### 1.2 Responsibilities
*   Execute render loop (frame-by-frame)
*   Select GPU/CPU rendering strategy
*   Encode frames to video (H.264/H.265)
*   Manage render context and progress
*   Validate infrastructure readiness

### 1.3 Ownership Boundaries

| Action | Owner |
| :--- | :--- |
| PSD analysis | scripting |
| Motion paths | animator |
| Layer compositing | compositor |
| **Video encoding** | **rendering** |
| File I/O | system |

---

## 2. Domain Model

### 2.1 Shared Structures (Cross-Module)

| Structure | Attributes | Used By |
| :--- | :--- | :--- |
| **Frame Buffer** | `pixels`, `width`, `height`, `format` | compositor, rendering |
| **Timeline** | `total_duration`, `fps`, `actions` | animator, rendering |

### 2.2 Feature-Specific Structures (Rendering Only)

| Structure | Attributes | Purpose |
| :--- | :--- | :--- |
| **Render Context** | `frame_index`, `total_frames`, `status` | Loop state |
| **Render Config** | `codec`, `quality`, `pixel_format` | Encoding settings |
| **Render Strategy** | `type`, `device`, `capabilities` | GPU/CPU selection |
| **Progress Event** | `percent`, `phase`, `message` | Status updates |

### 2.3 Constants

**Shared:** `DEFAULT_FPS`, `MIN_LAYER_DURATION`

**Feature-specific:** `H264`, `H265`, `CRF_18`, `YUV420P`, `GPU`, `CPU`

---

## 3. Contracts

### 3.1 Ports (Outbound)
*   **Video Port:** Write frames to video file. Implemented by infrastructure.
*   **GPU Port:** Execute GPU rendering operations. Implemented by infrastructure.

### 3.2 Protocols (Inbound)
*   **Frame Provider:** Frame Index → Frame Buffer
*   **Progress Reporter:** Progress Event → External callback

### 3.3 Aggregate (Facade)
*   **Rendering Aggregate:** Animation States → Video File

---

## 4. Functional Requirements

### 4.1 Render Loop
*   FR 1.1: Iterate over frames from animation plan
*   FR 1.2: Coordinate animator and compositor per frame
*   FR 1.3: Manage render context state

### 4.2 Render Strategies
*   FR 2.1: Support GPU rendering (CUDA)
*   FR 2.2: Support CPU rendering (fallback)
*   FR 2.3: Auto-select based on availability

### 4.3 Video Encoding
*   FR 3.1: Encode frames via FFmpeg
*   FR 3.2: Support H.264/H.265 codecs
*   FR 3.3: Report progress during encoding

---

## 5. Output Flow

```
Rendering → Video File (MP4)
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
| NFR-1 | Render 1000 frames (1080p) < 5 minutes |
| NFR-2 | Support 4K resolution |
| NFR-3 | Progress updates every 100ms |

---

## 8. Error Handling

| Scenario | Fallback |
| :--- | :--- |
| GPU unavailable | Fallback to CPU |
| FFmpeg error | Retry with simpler codec |
| Disk full | Stop, report error |

---

## 9. Acceptance Criteria

*   AC-1: Each layer has at least one file with correct prefix
*   AC-2: Zero forbidden suffixes in capabilities/infrastructure
*   AC-3: Zero cross-layer import violations
*   AC-4: 100 frames → Valid MP4 output
*   AC-5: Progress events fire during render
*   AC-6: GPU/CPU strategy selection works

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Output specifications (H.264, 1920x1080, CRF 18), capability pipeline |
| [RULES_AES.md](RULES_AES.md) | Naming conventions, import boundaries, role rules (AES403/AES404) |
| [AGENTS.md](AGENTS.md) | Module paths, testing commands, FFmpeg toolchain |
