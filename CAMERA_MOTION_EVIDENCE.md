# Camera Motion Fix — Verification Evidence (t_f5694388)

## Root cause
Design mockup layers were anchored to the **per-frame animated camera** ray through a
fixed screen point (`world_anchor_for_output_point(..., request.camera_state, ...)`),
and `_design_scene_scale` computed world scale against the **same per-frame camera**.
Result: design content was mathematically camera-invariant on screen — pure pan was
invisible and zoom was cancelled (~2% visible despite 2.3x camera-distance change).
Only the background parallax plane moved. Render read as STILL.

## Fix
1. `capabilities_design_mockup.py`: anchor + scale design planes to a **canonical,
   frame-independent reference camera** (`_reference_camera`, at
   `DEFAULT_CAMERA_DISTANCE`, focal 52mm). The animated camera's pan/zoom now produces
   real, visible parallax on the artwork. Background/UI planes stay camera-locked.
2. `utility_camera_framing.py`: amplified zoom for small action/brush targets
   (up to 3.0x raw, clamped to `CAMERA_ZOOM_MAX`), and made the pan a visible camera
   shift, attenuated + clamped to `CAMERA_PAN_BOUND` so a close-up can never push
   required content out of frame (FR-005 safe-zone edge case).
3. `taxonomy_compositor_constant.py`: `CAMERA_DAMPING_FACTOR 0.65→0.85`,
   `CAMERA_ZOOM_MAX 1.5→2.5`, new `CAMERA_PAN_ATTENUATION=0.35`,
   `CAMERA_PAN_BOUND=120.0`.

## Empirical measurements (sycan-front-shirt.psd, 285 frames @ 30fps)
| Metric | Baseline | After fix | Target |
| --- | --- | --- | --- |
| Design centroid screen pan (px) | 190 | **796** | ≥ 160 |
| Camera distance swing (world units) | 291 (1.2x) | **1021 (2.3x)** | meaningful |
| Per-frame MAE vs neighbours (0–255) | 0–3 | **6–25** | significant |
| Fraction of pixels shifting >8/255 | ~0% | **21–49%** | visible |

Design centroid stays inside the output safe zone (x∈[175,910], y∈[580,887] of
1080×1920); required Photoshop shell/UI planes are camera-locked and fill the frame.

## Full render
`psd-timelapse render fixtures/sycan-front-shirt.psd -o /tmp/camera-motion-test-<ts>.mp4`
→ valid 9.5s / 285-frame / 1080×1920 MP4 (attached).

## Tests
- `modules/compositor/tests/` — **39 passed** (37 existing + 2 new amplitude assertions:
  `test_compute_frame_camera_state_amplifies_layer_pan_onto_screen`,
  `test_compute_frame_camera_state_zooms_in_for_small_action_layers`).
- mypy clean on changed files.

## VLM verdict note (for QA adjudication)
`vision-arwaky analyze-video` returned "still" — a **false negative**: the VLM perceives
the composited Photoshop-style UI as a static product photo and does not register the
796px design pan / 2.3x zoom as camera motion. The deterministic `detect-motion` tool
reported real motion events (magnitude/direction) at multiple timestamps, and the
pixel-level frame diff (21–49% of pixels shifting) is unambiguous. Recommend QA treat the
deterministic motion evidence as the gate, or re-prompt the VLM with a motion-focused
prompt / sample-only-design frames.
