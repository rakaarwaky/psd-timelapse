# Rendering Module — Feature Requirements Document

**Status:** Deprecated (merging into compositor module)
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Rendering module converts frame buffers into video output. **NOTE: This module is being merged into the compositor module.** All rendering infrastructure (FFmpeg, GPU/CPU strategies, progress reporting) will become infrastructure layer inside compositor.

### 1.2 Responsibilities

* Execute render loop (frame-by-frame)
* Select GPU/CPU rendering strategy
* Encode frames to video (H.264/H.265)
* Manage render context and progress
* Report progress during encoding

### 1.3 Ownership Boundaries

| Action             | Owner         |
| :------------------- | :-------------- |
| PSD analysis       | scripting     |
| Motion paths       | animator      |
| **Layer compositing** | **compositor** |
| **Video encoding** | **compositor** |
| File I/O           | system        |

---

## 2. Functional Requirements

### 2.1 Render Loop

* FR 1.1: Iterate over frames from animation plan
* FR 1.2: Coordinate animator and compositor per frame
* FR 1.3: Manage render context state

### 2.2 Render Strategies

* FR 2.1: Support GPU rendering (CUDA)
* FR 2.2: Support CPU rendering (fallback)
* FR 2.3: Auto-select based on availability

### 2.3 Video Encoding

* FR 3.1: Encode frames via FFmpeg
* FR 3.2: Support H.264/H.265 codecs
* FR 3.3: Report progress during encoding

---

## 3. Output Flow

```
FrameBuffers + Timeline → RenderLoop → [FrameIteration]
                                        ↓
                        RenderStrategy → [GPU/CPU]
                                        ↓
                        VideoEncoder → MP4 File
```

---

## 4. Non-Functional Requirements

| ID    | Requirement                            |
| :------ | :--------------------------------------- |
| NFR-1 | Render 1000 frames (1080p) < 5 minutes |
| NFR-2 | Support 4K resolution                  |
| NFR-3 | Progress updates every 100ms           |

---

## 5. Error Handling

| Scenario        | Fallback                 |
| :---------------- | :------------------------- |
| GPU unavailable | Fallback to CPU          |
| FFmpeg error    | Retry with simpler codec |
| Disk full       | Stop, report error       |

---

## 6. Acceptance Criteria

* AC-1: Every capability uses the correct naming prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 100 frames → Valid MP4 output
* AC-5: Progress events fire during render
* AC-6: GPU/CPU strategy selection works
* AC-7: All functions inside classes (AES303)

---

## 7. Testing Strategy

**Test suites:**

* *Integration* — cross-capability interaction.
* *Unit* — isolated capability behavior.
* *Contract* — protocol/port compliance.
* *Fixtures* — reusable test data in conftest.py.

## See Also

| Document                           | Role                                                                  |
| ------------------------------------ | ----------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Output specifications (H.264, 1920x1080, CRF 18), capability pipeline |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, role rules (AES403/AES404)     |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands, FFmpeg toolchain                      |
