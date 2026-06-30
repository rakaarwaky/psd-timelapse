# Animator Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context
The Animator module converts timeline actions into animation states. It handles motion paths, keyframe interpolation, and camera movement.

### 1.2 Responsibilities
*   Generate Bezier motion paths
*   Interpolate keyframes (position, zoom, opacity)
*   Handle brush stroke animation (pixel reveal)
*   Handle drag animation (layer repositioning)
*   Execute camera pan/zoom transitions

### 1.3 Ownership Boundaries

| Action | Owner |
| :--- | :--- |
| PSD analysis & narrative | scripting |
| **Motion paths & interpolation** | **animator** |
| Layer compositing | compositor |
| Video encoding | rendering |
| File I/O | system |

---

## 2. Domain Model

### 2.1 Shared Structures (Cross-Module)

| Structure | Attributes | Used By |
| :--- | :--- | :--- |
| **Layer** | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | all |
| **Timeline Action** | `layer_id`, `start_time`, `duration`, `reveal_style` | animator, compositor |
| **Timeline** | `total_duration`, `fps`, `actions` | animator, rendering |

### 2.2 Feature-Specific Structures (Animator Only)

| Structure | Attributes | Purpose |
| :--- | :--- | :--- |
| **Motion Path** | `points`, `easing`, `duration` | Bezier curve definition |
| **Keyframe** | `time`, `position`, `zoom`, `opacity` | Single animation state |
| **Animation State** | `layer_id`, `keyframes`, `path` | Complete layer animation |
| **Camera State** | `position`, `zoom`, `focus_point` | Camera at specific time |
| **Brush Stroke** | `mask`, `pressure`, `speed` | Pixel reveal parameters |

### 2.3 Constants

**Shared:** `BRUSH`, `DRAG`, `FADE`, `INSTANT`

**Feature-specific:** `EASE_IN`, `EASE_OUT`, `EASE_IN_OUT`, `LINEAR`, `DEFAULT_SPEED`

---

## 3. Contracts

### 3.1 Ports (Outbound)
*   **Image Processing Port:** Apply transforms to pixel data. Implemented by infrastructure.

### 3.2 Protocols (Inbound)
*   **Motion Generator:** Action + Context → Motion Path
*   **Keyframe Interpolator:** Path + Time → Animation State
*   **Camera Director:** Focus Points + Timeline → Camera States

### 3.3 Aggregate (Facade)
*   **Animator Aggregate:** Timeline + Layers → Animation States

---

## 4. Functional Requirements

### 4.1 Motion Generation
*   FR 1.1: Generate cubic Bezier curves for motion paths
*   FR 1.2: Support easing functions (ease-in, ease-out, linear)
*   FR 1.3: Calculate path direction from layer orientation

### 4.2 Brush Animation
*   FR 2.1: Generate reveal mask from brush parameters
*   FR 2.2: Animate pixel-by-pixel reveal with pressure simulation

### 4.3 Drag Animation
*   FR 2.3: Animate layer repositioning with smoothed paths

### 4.4 Camera
*   FR 3.1: Handle camera pan/zoom with Bezier paths
*   FR 3.2: Coordinate camera with layer animations

---

## 5. Output Flow

```
Animator → AnimationStates → Compositor → FrameBuffer → Rendering
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)
*   Pattern: `[layer]_[concept]_[suffix]`
*   Capabilities/Infrastructure: flexible suffix (avoid `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate`)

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
| NFR-1 | Interpolate 100 keyframes < 100ms |
| NFR-2 | Support 60 FPS output |
| NFR-3 | Memory < 1GB during animation |

---

## 8. Error Handling

| Scenario | Fallback |
| :--- | :--- |
| Invalid motion path | Use linear interpolation |
| Missing keyframes | Interpolate from neighbors |
| Camera bounds exceeded | Clamp to canvas bounds |

---

## 9. Acceptance Criteria

*   AC-1: Each layer has at least one file with correct prefix
*   AC-2: Zero forbidden suffixes in capabilities/infrastructure
*   AC-3: Zero cross-layer import violations
*   AC-4: 10 actions → AnimationStates with 10 entries
*   AC-5: Brush animation produces valid reveal mask
*   AC-6: Camera states have minimum 2 keyframes

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Motion system (Bezier curves), animation types, World-Camera-Viewport model |
| [RULES_AES.md](RULES_AES.md) | Naming conventions, import boundaries, role rules (AES403/AES404) |
| [AGENTS.md](AGENTS.md) | Module paths, testing commands |
