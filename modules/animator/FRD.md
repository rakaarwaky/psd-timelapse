# FRD — PSD Timelapse Animator

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Animator module converts the Scripting manifest into deterministic animation data for the Compositor. It generates motion keyframes, brush pressure/path data. It is the sole owner of motion and temporal logic. It does not read PSD pixels, decide layer order, composite images, or encode MP4.

```text
Scripting manifest → Animator manifest → Compositor
```

## Functional Requirements

### FR-ANIMATOR-001: Drag Path Animator

**Description:** The Animator generates reproducible keyframes for each animated layer describing continuous movement.

#### Business Logic

- Drag keyframes describe a continuous movement from the selected source direction to the layer's PSD-native destination.
- The source point lies one off-screen margin before the destination along the axis the direction names, where that margin is `max(DRAG_OFFSCREEN_MIN_DISTANCE, bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR, bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR)` over the layer's sanitized bounds, with `DRAG_OFFSCREEN_MIN_DISTANCE = 1750.0` and `DRAG_OFFSCREEN_SCALE_FACTOR = 2.2`.
- A `center` source names no entrance offset: the layer settles in place.
- The final keyframe holds the target position for all later frames.

#### Edge Cases

- Invalid bounds (NaN/non-finite coordinates, zero or negative dimensions) fall back to a sanitized linear path from the source edge.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Animator generates reproducible keyframes for each animated layer describing continuous movement. |
| Business Rules | Drag keyframes describe a continuous movement from the selected source direction to the layer's PSD-native destination. The source point lies one off-screen margin before the destination along the axis the direction names, where that margin is `max(DRAG_OFFSCREEN_MIN_DISTANCE, bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR, bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR)` over the layer's sanitized bounds, with `DRAG_OFFSCREEN_MIN_DISTANCE = 1750.0` and `DRAG_OFFSCREEN_SCALE_FACTOR = 2.2`. A `center` source names no entrance offset: the layer settles in place. The final keyframe holds the target position for all later frames. |
| Edge Cases | Invalid bounds (NaN/non-finite coordinates, zero or negative dimensions) fall back to a sanitized linear path from the source edge. |
| Capability | DragPathAnimator |
| Protocol | `IAnimatorProtocol` |
| Method | `execute` |
| Input | Scripting manifest layer coordinates, source direction, frame timing |
| Output | `motion_keyframes` with explicit per-frame positions in Base Canvas Coordinates |
| Error | Invalid bounds fall back to sanitized linear path |
| Event | None |
| Test | `generate_drag_keyframes` with valid layer coordinates returns explicit per-frame positions; with invalid bounds falls back to sanitized linear path |
| Metric | None |

### FR-ANIMATOR-002: Brush Path Animator

**Description:** The Brush Path Animator generates reveal-window arithmetic per frame for brush path animation.

#### Business Logic

- Reveal window is computed per frame from brush progress.
- The clamp flag returns as a 3-tuple.

#### Edge Cases

- Clip-mask clamp applied at frame boundary.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Brush Path Animator generates reveal-window arithmetic per frame for brush path animation. |
| Business Rules | Reveal window is computed per frame from brush progress. The clamp flag returns as a 3-tuple. |
| Edge Cases | Clip-mask clamp applied at frame boundary. |
| Capability | BrushPathAnimator |
| Protocol | `IAnimatorProtocol` |
| Method | `execute` |
| Input | Brush progress, frame timing |
| Output | Reveal frame range per frame |
| Error | None |
| Event | None |
| Test | `compute_reveal_frame_range` with brush progress returns reveal window per frame; clip-mask clamp lands returns 3-tuple clamp flag |
| Metric | None |

### FR-ANIMATOR-003: Manifest Writer

**Description:** The Manifest Writer writes the animator manifest consumed by the Compositor.

#### Business Logic

- Animator manifest is written deterministically from animation data.
- Manifest preserves metadata for motion and brush keyframes.

#### Edge Cases

- None.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Manifest Writer writes the animator manifest consumed by the Compositor. |
| Business Rules | Animator manifest is written deterministically from animation data. Manifest preserves metadata for motion and brush keyframes. |
| Edge Cases | None. |
| Capability | ManifestWriter |
| Protocol | `IAnimatorProtocol` |
| Method | `execute` |
| Input | Animation data (motion keyframes, brush data) |
| Output | Animator manifest file |
| Error | None |
| Event | None |
| Test | `write_manifest` with valid animation data writes animator manifest |
| Metric | None |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `AnimatorOrchestrator` |
| Aggregate | `AnimatorAggregate` |
| Method | `execute` |
| Request | `AnimatorRequestVO` |
| Response | `AnimatorResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
