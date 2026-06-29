# Animator Module - Feature Requirements Document (FRD)

## 1. Metadata
*   **Feature Name:** PSD Timelapse Animator Module
*   **Document Version:** 1.0
*   **Status:** Draft

---

## 2. Overview

### Context
Animator module bertanggung jawab untuk **motion paths** dan **keyframe interpolation**. Module ini mengubah timeline actions menjadi animation states.

### Goals
- Generate motion paths (Bezier curves)
- Interpolate keyframes
- Handle brush stroke animation
- Handle drag animation
- Camera director (pan/zoom)

### Non-Goals
- PSD analysis (tugas scripting module)
- Layer compositing (tugas compositor module)
- Video encoding (tugas rendering module)

---

## 3. Functional Requirements

### 3.1. Motion Generation
*   **FR 1.1:** System shall generate cubic Bezier curves untuk motion paths
*   **FR 1.2:** System shall support easing functions (ease-in, ease-out, ease-in-out, linear)
*   **FR 1.3:** System shall calculate path direction berdasarkan layer orientation

### 3.2. Animation Types
*   **FR 2.1:** System shall handle brush stroke animation (pixel-by-pixel reveal)
*   **FR 2.2:** System shall handle drag animation (layer repositioning)
*   **FR 2.3:** System shall generate reveal masks

### 3.3. Temporal Orchestration
*   **FR 3.1:** System shall manage timeline state
*   **FR 3.2:** System shall enforce temporal constraints
*   **FR 3.3:** System shall handle frame-by-frame evaluation

### 3.4. Camera
*   **FR 4.1:** System shall handle camera pan/zoom with Bezier paths
*   **FR 4.2:** System shall coordinate camera with layer animations

---

## 4. Module Boundaries

### Animator Module SHALL NOT:
*   **FR 5.1:** Parse PSD files (tugas scripting module)
*   **FR 5.2:** Classify layers (tugas scripting module)
*   **FR 5.3:** Composite layers into frames (tugas compositor module)
*   **FR 5.4:** Encode video (tugas rendering module)

---

*FRD v1.0 · PSD Timelapse Animator Module*
