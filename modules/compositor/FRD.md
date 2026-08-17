# FRD — Compositor Module

**Status:** P0 contract baseline

**Audience:** Engineers and QA implementing frame composition and MP4 handoff.

## 1. System Overview

The Compositor turns the Scripting and Animator manifests plus PSD layer images into one RGBA frame per frame index. It applies visibility, sequential hold behavior, drag positions, brush reveal masks, z-order, alpha compositing, locked-camera output, and portrait output preparation. FFmpeg receives the prepared frames through the sequential controller.

```text
PSD layer images + scripting manifest + animator manifest
    → manifest-driven composition
    → locked-camera and letterbox preparation
    → FFmpeg frame handoff
    → H.264 MP4
```

## 2. Functional Requirements

### FR-001: Compose by manifest identity

The compositor shall resolve each manifest layer to the corresponding PSD-native image and bounds. It shall not infer layer ordering from filesystem order or reclassify layers at render time.

### FR-002: Apply visibility and sequential hold

The background layer remains visible throughout the render. An animated layer is hidden before its start range, progressively revealed during its active range, and held visible after completion. A completed layer must not disappear when the next layer begins.

### FR-003: Apply drag motion

For `DRAG`, the compositor shall place the full layer using the interpolated position from Animator and preserve full layer opacity. The layer shall settle at its PSD-native target position.

### FR-004: Apply brush reveal mask

For `BRUSH`, the compositor shall use Animator pressure/path data to build a progressive alpha mask over the artwork. The entire artwork must not be faded as a substitute for a brush reveal. The final state shall be a fully opaque artwork layer at the PSD-native position.

### FR-005: Composite layers correctly

The compositor shall sort by documented z-order, apply source visibility, clip destinations safely, and alpha-composite layers without losing content outside the portrait viewport. Invalid or unsupported blend modes shall fall back to Normal and report the condition through the normal error/progress path.

### FR-006: Prepare portrait output

The 1:1 PSD canvas shall fit inside the configured 9:16 output using letterboxing rather than horizontal cropping. Default output is 1080 × 1920. The P0 camera shall remain locked after composition; no pan, zoom, crop, or brightness animation is permitted.

### FR-007: Hand off frames to encoding

The compositor shall provide one prepared frame at a time to the sequential controller. It shall not create parallel render workers, batch jobs, schedulers, or distributed locks.

## 3. Inputs and Outputs

| Item | Contract |
|---|---|
| Input layer images | Root PSD layers with PSD-native bounds and RGBA pixels |
| Input scripting manifest | Ordered layer metadata, visibility, ranges, animation type, direction |
| Input animator manifest | Motion keyframes, brush pressure/path, camera keyframes |
| Output frame | Prepared RGBA/RGB frame at configured output dimensions |
| Encoding output | H.264 MP4 through FFmpeg adapter |

## 4. Error Handling

| Scenario | Required behavior |
|---|---|
| Missing manifest layer image | Stop with layer-specific error |
| Invalid destination | Clip safely and preserve valid in-frame pixels |
| Invalid blend mode | Fall back to Normal |
| Invalid brush data | Use documented directional fallback or fail validation before encoding |
| Cancellation | Stop at the next frame boundary and remove partial output |
| FFmpeg failure | Propagate error to the sequential controller |

## 5. Non-functional Requirements

Composition must be deterministic for identical manifests, source images, and configuration. The implementation shall preserve side-layer visibility under portrait output, avoid unbounded memory growth, and remain free of lint, type, security, and AES bypasses.

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | Frame 0 contains only the static mockup base for the hoodie fixture |
| AC-002 | Center, right, and left designs appear in sequential order and remain visible after reveal |
| AC-003 | Drag moves a complete layer without whole-layer fade |
| AC-004 | Brush reveals a directional area mask without whole-layer fade |
| AC-005 | Portrait output preserves both PSD side regions through letterboxing |
| AC-006 | Final MP4 is H.264, 1080 × 1920, 30 FPS, and yuv420p by default |
| AC-007 | Cancellation removes partial output and updates controller state |

## 7. Testing Strategy

Unit tests cover manifest composition, position offsets, hold-after-reveal, brush masks, clipping, letterbox geometry, and locked-camera behavior. Integration tests cover the full PSD-to-MP4 path, progress monotonicity, re-entrancy protection, cancellation, and ffprobe metadata.

## References

[1]: ../../PRD.md "Product requirements for the sequential local controller"

[2]: ../animator/FRD.md "Animator output contract"

[3]: ../../tests/integration/test_p0_psd_to_mp4.py "P0 end-to-end acceptance test"
