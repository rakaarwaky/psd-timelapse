# FRD — PSD Timelapse Animator

## 1. System Overview

The Animator module converts the Scripting manifest into deterministic animation data for the Compositor. It generates motion keyframes, brush pressure/path data. It is the sole owner of motion and temporal logic. It does not read PSD pixels, decide layer order, composite images, or encode MP4.

```text
Scripting manifest → Animator manifest → Compositor
```

## 2. Functional Requirements

### FR-001: Drag Path Animator

- **Description**: The Animator generates reproducible keyframes for each animated layer describing continuous movement.
- **Input**: Scripting manifest layer coordinates, source directions, frame timing, and animation type (`DRAG`).
- **Output**: `motion_keyframes` containing explicit per-frame positions in Base Canvas Coordinates (pixels).
- **Business Rules**: Drag keyframes shall describe a continuous movement from the selected source direction to the layer's PSD-native destination. The final keyframe shall hold the target position for all later frames.
- **Edge Cases**: An invalid path (e.g., NaN coordinates, self-intersecting beziers, or out-of-bounds control points) shall fall back to a valid linear path from the source edge.
- **Error Handling**: Missing required keyframes must reconstruct from valid neighboring boundary states.

### FR-002: Brush Path Animator

- **Description**: The Animator generates reveal progress data for objects using the `BRUSH` action.
- **Input**: Scripting manifest layer metadata, brush paths, and timing intervals.
- **Output**: `brush_keyframes` containing brush path, size, pressure progression, and frame timing.
- **Business Rules**: Pressure shall progress monotonically from unrevealed to fully revealed while the artwork alpha remains full (opacity is `1.0`).
- **Edge Cases**: Missing or invalid brush path uses a valid directional fallback along the object's longest axis.
- **Error Handling**: An unresolvable brush path reports a capability-owned validation error.

### FR-003: Manifest Writer

- **Description**: The Animator carries forward required layer metadata from Scripting.
- **Input**: Scripting manifest.
- **Output**: Animator manifest.
- **Business Rules**: It shall preserve layer IDs, names, frame ranges, animation types, and source directions from Scripting. It shall not replace the Scripting manifest's layer ordering.
- **Edge Cases**: Unknown layer metadata fields are ignored.
- **Error Handling**: Schema mismatch between Scripting output and Animator expectation stops execution with a validation error.

## 3. API Contract

| Operation             | Input                                                                | Output                              | Description                                                      |
| ----------------------- | ---------------------------------------------------------------------- | ------------------------------------- | ------------------------------------------------------------------ |
| `generate_drag_path`  | Scripting manifest layer coordinates, source direction, frame timing | `motion_keyframes` `List[Position]` | Generate reproducible continuous movement for`DRAG` layers.      |
| `generate_brush_path` | Scripting manifest layer metadata, brush paths, timing intervals     | `brush_keyframes` `List[BrushData]` | Generate pressure progression and path data for`BRUSH` reveal.   |
| `preserve_manifest`   | Scripting manifest                                                   | Animator manifest                   | Forward required layer metadata securely without altering order. |

## 4. Integration Points

- **3rd Party**: None (The Animator is a pure logic module with no external side-effects).
- **Internal**: **Scripting** provides the input manifest. **Compositor** consumes the generated `motion_keyframes` and `brush_keyframes`. Shared scene taxonomy provides `Position` and `BrushData` values.

## 5. Acceptance Criteria


| ID     | Capability | Acceptance criterion                                            |
| -------- | ------------ | ----------------------------------------------------------------- |
| AC-001 | FR-001     | Drag keyframes settle at PSD-native base-canvas coordinates.    |
| AC-002 | FR-002     | Brush keyframes output deterministic reveal pressure/path data. |
| AC-003 | FR-003     | Animator preserves scripting manifest layer order and metadata. |

## 6. Testing Strategy

Unit tests must cover Bezier validation (specifically the linear fallback triggers), drag interpolation, brush pressure monotonicity, manifest identity preservation (layer order and metadata matching), and strict coordinate space enforcement (Base Canvas). Compositor integration tests must verify that Animator pathing and motion data are correctly consumed.
