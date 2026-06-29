# Compositor Module - Feature Requirements Document (FRD)

## 1. Metadata
*   **Feature Name:** PSD Timelapse Compositor Module
*   **Document Version:** 1.0
*   **Status:** Draft

---

## 2. Overview

### Context
Compositor module bertanggung jawab untuk **layer compositing** dan **frame assembly**. Module ini mengubah animation states menjadi frame buffers.

### Goals
- Composite layers dengan blend modes
- Apply opacity dan visibility
- Render cursor overlay
- Apply viewport framing
- Generate RGBA frame buffers

### Non-Goals
- PSD analysis (tugas scripting module)
- Motion path generation (tugas animator module)
- Video encoding (tugas rendering module)

---

## 3. Functional Requirements

### 3.1. Layer Compositing
*   **FR 1.1:** System shall apply blend modes (Normal, Multiply, Screen, Overlay, dll)
*   **FR 1.2:** System shall handle layer opacity
*   **FR 1.3:** System shall manage layer z-ordering

### 3.2. Frame Assembly
*   **FR 2.1:** System shall compose layers into RGBA frame buffer
*   **FR 2.2:** System shall apply cursor overlay (brush/drag cursor)
*   **FR 2.3:** System shall apply UI overlay

### 3.3. Viewport
*   **FR 3.1:** System shall handle camera-to-viewport transforms
*   **FR 3.2:** System shall support multi-resolution output

---

## 4. Module Boundaries

### Compositor Module SHALL NOT:
*   **FR 4.1:** Parse PSD files (tugas scripting module)
*   **FR 4.2:** Generate motion paths (tugas animator module)
*   **FR 4.3:** Encode video (tugas rendering module)
*   **FR 4.4:** Manage render loop (tugas rendering module)

---

*FRD v1.0 · PSD Timelapse Compositor Module*
