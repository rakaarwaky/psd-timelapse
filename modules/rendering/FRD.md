# Rendering Module - Feature Requirements Document (FRD)

## 1. Metadata
*   **Feature Name:** PSD Timelapse Rendering Module
*   **Document Version:** 1.0
*   **Status:** Draft

---

## 2. Overview

### Context
Rendering module bertanggung jawab untuk **frame rendering** dan **video encoding**. Module ini mengubah frame buffers menjadi video output.

### Goals
- Execute render loop (frame-by-frame)
- Handle GPU/CPU rendering strategies
- Encode frames ke video (H.264/H.265)
- Manage render context dan progress

### Non-Goals
- PSD analysis (tugas scripting module)
- Motion path generation (tugas animator module)
- Layer compositing (tugas compositor module)

---

## 3. Functional Requirements

### 3.1. Render Loop
*   **FR 1.1:** System shall iterate over frames dari animation plan
*   **FR 1.2:** System shall coordinate animator, compositor per frame
*   **FR 1.3:** System shall manage render context

### 3.2. Render Strategies
*   **FR 2.1:** System shall support GPU rendering (CUDA)
*   **FR 2.2:** System shall support CPU rendering (fallback)
*   **FR 2.3:** System shall select strategy based on availability

### 3.3. Video Encoding
*   **FR 3.1:** System shall encode frames ke video (FFmpeg)
*   **FR 3.2:** System shall support H.264/H.265 codecs
*   **FR 3.3:** System shall handle progress reporting

### 3.4. Infrastructure
*   **FR 4.1:** System shall validate infra readiness
*   **FR 4.2:** System shall manage engine state transitions

---

## 4. Module Boundaries

### Rendering Module SHALL NOT:
*   **FR 5.1:** Parse PSD files (tugas scripting module)
*   **FR 5.2:** Generate motion paths (tugas animator module)
*   **FR 5.3:** Composite layers (tugas compositor module)

---

*FRD v1.0 · PSD Timelapse Rendering Module*
