# FRD — Animator Module

**Status:** P0 contract baseline

**Audience:** Engineers and QA implementing motion, brush reveal, drag, and camera state generation.

## 1. System Overview

The Animator module converts the Scripting manifest into deterministic animation data for the Compositor. It generates motion keyframes, brush pressure/path data, drag positions, and camera keyframes. It does not read PSD pixels, decide layer order, composite images, or encode MP4.

```text
Scripting manifest → timeline/keyframe generation → Animator manifest → Compositor
```

## 2. Supported Animation Contract

The product has exactly two animated layer modes plus a static state:

| Mode | Required visual behavior | Forbidden behavior |
|---|---|---|
| `DRAG` | Move the complete layer from its source position to the PSD-native target with full layer opacity | Position jumps, disappearing previous layers, or using fade as the motion |
| `BRUSH` | Keep the artwork at its target position and progressively expose it through brush pressure/path data | Fading the entire artwork from opacity `0` to `1` |
| `NONE` | Keep the layer static and visible according to the scripting manifest | Treating the background as an animated design |

Opacity is not an animation mode. For brush keyframes, opacity remains full and pressure represents reveal progress. The Compositor is responsible for applying the brush reveal mask to pixels.

## 3. Functional Requirements

### FR-001: Generate motion keyframes

The module shall generate reproducible keyframes for each animated layer. Drag keyframes shall contain target position, source position or offset, easing, and frame timing. Invalid paths shall fall back to a valid linear path.

### FR-002: Generate brush reveal data

Brush data shall contain a valid path or directional reveal description, pressure progression, brush size/tool information where available, and frame timing. Pressure shall progress from unrevealed to fully revealed while the artwork alpha remains full before masking.

### FR-003: Generate drag data

Drag data shall describe a continuous movement from the selected source direction to the layer's PSD-native destination. The final keyframe shall hold the target position for all later frames in which the layer remains visible.

### FR-004: Generate camera state

Camera output shall contain at least two keyframes, support pan/zoom interpolation, and clamp the viewport to canvas bounds. Camera motion must not alter layer ordering or change the animation mode.

### FR-005: Preserve manifest identity

Animator output shall preserve layer IDs, names, frame ranges, animation types, and source directions from Scripting. It may add motion and brush data but shall not replace the Scripting manifest's layer ordering.

## 4. Data Contract

| Field | `DRAG` | `BRUSH` | `NONE` |
|---|---|---|---|
| `motion_keyframes` | Required | Optional for camera/position metadata | Empty or absent |
| `drag_keyframes` | Required | Empty or absent | Empty or absent |
| `brush_keyframes` | Empty or absent | Required | Empty or absent |
| `opacity` | Full layer opacity; no fade contract | `1.0` at each brush keyframe | Static opacity |
| `pressure` | Not used for reveal | Reveal progress | Not used |
| `source_direction` | Entry direction | Brush direction | Empty |

## 5. Error Handling

| Scenario | Required behavior |
|---|---|
| Invalid motion path | Use documented linear fallback |
| Missing keyframes | Reconstruct from valid neighboring or boundary state |
| Invalid brush path | Use a valid directional fallback and report the condition |
| Camera bounds exceeded | Clamp to canvas bounds |
| Manifest schema mismatch | Stop animation handoff with an actionable validation error |

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | A valid scripting manifest produces a valid animator manifest |
| AC-002 | Drag keyframes move continuously and settle at PSD-native target coordinates |
| AC-003 | Brush keyframes use full opacity and pressure/path as reveal progress |
| AC-004 | A brush render reveals an area mask rather than fading the whole artwork |
| AC-005 | Camera output contains at least two bounded keyframes |
| AC-006 | Layer order and sequential ranges are preserved from Scripting |
| AC-007 | Re-running the same manifest produces the same animation data |

## 7. Testing Strategy

Unit tests cover Bezier/easing, drag interpolation, brush pressure/path generation, camera bounds, manifest serialization, and mode-specific opacity semantics. Compositor unit tests verify that brush pressure becomes a reveal mask and never becomes a whole-layer fade. P0 integration tests verify the complete manifest handoff and MP4 output.

## References

[1]: ../../PRD.md "Product requirements for the sequential local controller"

[2]: ../scripting/FRD.md "Scripting manifest producer contract"

[3]: ../compositor/FRD.md "Compositor pixel and mask consumer contract"
