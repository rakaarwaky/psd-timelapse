# Animator Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Animator module converts timeline actions into animation states. It handles motion paths, keyframe interpolation, and camera movement.

### 1.2 Responsibilities

* Generate Bezier motion paths
* Interpolate keyframes (position, zoom, opacity)
* Handle brush stroke animation (pixel reveal)
* Handle drag animation (layer repositioning)
* Execute camera pan/zoom transitions

### 1.3 Ownership Boundaries


| Action                           | Owner        |
| :--------------------------------- | :------------- |
| PSD analysis & narrative         | scripting    |
| **Motion paths & interpolation** | **animator** |
| Layer compositing                | compositor   |
| Video encoding                   | rendering    |
| File I/O                         | system       |

---

## 2. Functional Requirements

### 2.1 Motion Generation

* FR 1.1: Generate cubic Bezier curves for motion paths
* FR 1.2: Support easing functions (ease-in, ease-out, linear)
* FR 1.3: Calculate path direction from layer orientation

### 2.2 Brush Animation

* FR 2.1: Generate reveal mask from brush parameters
* FR 2.2: Animate pixel-by-pixel reveal with pressure simulation

### 2.3 Drag Animation

* FR 2.3: Animate layer repositioning with smoothed paths

### 2.4 Camera

* FR 3.1: Handle camera pan/zoom with Bezier paths
* FR 3.2: Coordinate camera with layer animations

---

## 3. Output Flow

```
Timeline + Layers → MotionGenerator → [MotionPath]
                                      ↓
                     KeyframeInterpolator → [AnimationState]
                                      ↓
                     CameraDirector → [CameraState]
                                      ↓
                     AnimatorAggregate → AnimationStates → Compositor
```

---

## 4. Non-Functional Requirements


| ID    | Requirement                       |
| :------ | :---------------------------------- |
| NFR-1 | Interpolate 100 keyframes < 100ms |
| NFR-2 | Support 60 FPS output             |
| NFR-3 | Memory < 1GB during animation     |

---

## 5. Error Handling


| Scenario               | Fallback                   |
| :----------------------- | :--------------------------- |
| Invalid motion path    | Use linear interpolation   |
| Missing keyframes      | Interpolate from neighbors |
| Camera bounds exceeded | Clamp to canvas bounds     |

---

## 6. Acceptance Criteria

* AC-1: Every capability uses the correct naming prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 10 actions → AnimationStates with 10 entries
* AC-5: Brush animation produces valid reveal mask
* AC-6: Camera states have minimum 2 keyframes

---

## 7. Testing Strategy

* **Test suites:**
  * *Unit* — isolated capability behavior.
  * *Integration* — cross-capability interaction.
  * *Contract* — protocol/port compliance.
  * *Fixtures* — reusable test data in conftest.py.

## See Also


| Document                           | Role                                                                        |
| ------------------------------------ | ----------------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Motion system (Bezier curves), animation types, World-Camera-Viewport model |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, role rules (AES403/AES404)           |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                              |
