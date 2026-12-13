# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.7.0] - 2026-12-13

### Fixed

- *(perf)* Update stale module import paths after shared/src consolidation (#551)
- *(animator)* Disable shot-boundary bg-fade opacity dip behind BG_FADE_ENABLED flag (#555)
- *(compositor)* Remove _HIDDEN_LAYER_NAMES filter for salip layer (#557)

### Other

- Gpu bound (#541)

* perf: skip PNG re-write on reveal-cache hit + downsample oversized textures

1. capabilities_design_mockup: skip rendered.save() when the reveal
   texture is already in the in-memory LRU cache (cache hit). The PNG
   was already written on the cache miss; re-writing ~147 MB every
   frame for the same cache key is pure I/O waste.

2. utility_gpu_rasterizer: downsample textures larger than 2x the
   pipeline FBO size before glTexImage2D. A 6100x6100 layer on a
   1080x1920 FBO is 37 Mpx (147 MB) but the GPU only samples ~2 Mpx;
   the resize cuts the PCIe transfer and VRAM footprint by ~18x.
   The model matrix uses the original dimensions so the world-space
   extent stays correct; GL_LINEAR filters the smaller texture up.

3. Fix pre-existing import path in unit_gpu_blend_modes test
   (taxonomy_renderer_fbo_vo moved from shared/ to renderer/ by PR #532).

CI: 957 passed, 1 pre-existing test-ordering failure (fails on base
commit cee4bc18 too), ruff/mypy/bandit/lint-arwaky green.

* perf: skip interaction PNG re-save on texture-store hit

generate_interaction_ui now checks peek_texture_shared before the
PNG encode: when the texture store already holds this frame's
overlay (cursor position unchanged between shutter sub-samples),
the ~20-50 ms PNG write is skipped. The GPU rasterizer reads the
pixels from the in-memory store via image_data, not from disk.

* perf: re-introduce PBO readback with triple-buffer ring and glReadPixels fallback

The PBO readback path was removed because glReadPixels into a
GL_PIXEL_PACK_BUFFER returned all-zero on one EGL driver. This re-introduces
the triple-buffer PBO ring with glMapBufferRange async DMA, plus a
self-disabling guard: when the PBO returns all-zero (the known driver bug)
or raises GL_INVALID_OPERATION, the ring disables itself and the caller
falls back to a direct glReadPixels into a Python bytes buffer.

The ring is allocated in init_pipeline (for the current FBO size) and
freed in release(). _read_frame_to_numpy is the single readback point
shared by render_frame, render_batch_np, and render_batch_interp; it
tries PBO first and falls back seamlessly.

No new test failures: the pre-existing test_run_blend_shader_pass_invokes_gl_pipeline
failure (import path after PR #532) is unchanged from baseline.

* perf: move UI shell compositing to GPU FBO pass (ui_composite)

The Photoshop UI shell was composited on CPU every frame:
shell.copy() (8.3 MB memcpy) + alpha_composite(rows) (1.7 MB strip
composite).  This change splits the shell into two textures:

- shell_image: the frame-invariant static chrome (header, toolbars,
  tabs, footer).  Cached per output size, uploaded once.
- rows_image: the per-frame Layers rows band.  Small (width ×
  rows_region_height), uploaded per frame.

The compositor's generate_photoshop_ui now returns (shell, rows)
instead of a pre-composited image.  The SceneLayer carries both via
the new ui_composite field (rows_image, (offset_x, offset_y)).

The GPU rasterizer draws the shell quad as before, then draws the
rows strip as a small quad at the offset position within the shell's
texture space.  No CPU alpha_composite.

The CPU software rasterizer falls back to the old behaviour: when a
layer has ui_composite set, it composites the rows onto the shell
in memory before projecting.  Debug composition and tests are
updated to match.

No new test failures: the pre-existing
test_run_blend_shader_pass_invokes_gl_pipeline failure is unchanged.

* perf: move interaction overlay to GPU sprite draws (cursor + brush ring)

Replace the full-canvas transparent overlay (8.3 MB PNG allocate, draw,
encode, texture upload per frame) with two small sprites (cursor 96×96,
brush ring variable) positioned at their projected output-frame
coordinates. The GPU rasterizer draws them as two small quads; the CPU
software rasterizer composites them in memory.

- CapabilitiesInteractionUI.generate_interaction_ui now returns
  InteractionSpriteVO (sprite images + positions) instead of a Path to
  a full-canvas PNG
- Frame composition builds up to two small SceneLayer sprites instead
  of one full-canvas interaction layer
- Debug composition composites sprites onto a canvas in memory for
  visual inspection
- Updated all test mocks and fixtures to match the new return type

* gpu-bound: add multiply/screen GPU blend passes, FX clip sidecar, PBO readback, and GPU helper extraction

- Route multiply/screen blend modes through FBO fragment shaders instead of glBlendFunc; update CPU fallback set and tests
- Write an FX clip sidecar in scene assembly that masks [FX] layers to the static base layer's content box
- Extract PBO readback ring, GPU interpolated-batch render, and UI composite draw pass into dedicated taxonomy modules to satisfy AES301 size budget in the GPU rasterizer
- Add output/ to .gitignore
- Fix mockup depth so FX layers anchor on the base plane (#543)

- Snap `[FX]` layers to the lowest non-FX static layer's z-index so
  perspective anchor+scale keeps them over the base artwork instead of
  displacing them onto their own depth
- Add `.cache/` to gitignore
- Hide salip layer to remove dark hoodie silhouette (#545)

* Hide salip layer to remove dark hoodie silhouette

The "salip" layer is a black hoodie shape that gets displaced by the
2.5D perspective and appears as a separate dark hoodie behind the yellow
hoodie in the timelapse render. Hiding it removes the artifact.

* fix(renderer): guard PBO GL symbol stub in headless CI

PBO initialize() called glGenBuffers(1) unconditionally, which is a
NoneType stub on headless CI (no GPU). The ring now degrades to an
empty ring when the GL symbols are unavailable, matching the
ring_available() guard pattern and the sibling modules' guarded-import
fallback.

Co-Authored-By: Grok <noreply@xAI.com>

---------

Co-authored-by: Grok <noreply@xAI.com>
- Deep clean: job queueing, shot-boundary glitch fix, CLI redesign (#548)

* I'll check the debug code in the gpu_rasterizer to understand what's staged there, since that looks problematic

I'll examine the staged diff more carefully, noting the debug writes in gpu_rasterizer, brush reveal changes, motion blur boundary detection, keyframe sampling shifts, opacity clamping, and motion blur opacity handling.

I have enough context now. The patch spans three distinct functional areas:

- **Animator:** persistent background layers (`animation_type: none`) now get opacity-dip keyframes at shot boundaries; brush/drag paths emit a lead-in keyframe one frame before the window
- **Compositor:** `_frame_keyframes` samples at `frame - 1` to adopt the lead-in pose (glide-in instead of teleport); brush reveal clamps `progress >= 1.0` through the frontier-copied alpha path (no completion pop)
- **Renderer:** motion-blur shutter detects keyframe boundaries (asymmetric per-segment velocity) and collapses to a single sample; opacity is only blended when the layer actually moved; a debug write to `/tmp` was added in `utility_gpu_rasterizer.py`

The `/tmp` debug block is clearly stray and should not be committed, but I'm asked to describe only the staged changes.

```
Smooth shot-boundary transitions in rendered output

- Animator: generate opacity-dip keyframes for persistent background layers
  at each shot boundary, and emit a 1-frame lead-in keyframe before the
  brush/drag reveal window so the first visible frame glides in from the
  layer's native or off-screen pose instead of teleporting onto screen
- Compositor: sample each layer's keyframe at frame-1 so the first visible
  frame adopts its lead-in pose, and render a fully-revealed progress >= 1.0
  through the frontier-copied alpha path to keep the completion frame
  contiguous with the last frontier frame
- Renderer: collapse the motion-blur shutter to a single sample when a
  keyframe boundary falls inside the window (asymmetric per-segment
  velocity), and only blend opacity when the layer actually moved so a
  short opacity dip is not smeared by the temporal pass

Note: the staged diff includes a stray debug write to /tmp/gpu_layer_dbg.txt
in utility_gpu_rasterizer.py that should be removed before committing.
```

* feat(cli): replace render/inspect/manifest with job-queue commands

- render now takes start with -i, returns the job ID immediately, and
  optionally waits for progress instead of blocking synchronously
- system queues new renders behind the active one and drains the queue on
  completion; list_runs now includes queued and active jobs
- job commands reduced to list/status/cancel, each addressing a run by --id
- drop the inspect/manifest verbs and legacy system/scripting/animator/
  compositor aliases so the CLI has one job-based surface
- add QUEUED to PipelineStage and QueuedJobVO, and expose GET_QUEUED_COUNT
- update the interactive studio help text to the new command syntax

* fix(renderer, animator, compositor): eliminate 1-frame shot-boundary glitch

The 3-sample shutter blend at keyframe boundaries was mixing the
previous frame's pose into the boundary frame, producing a sharp
double-image overlay at every brush-reveal / drag-and-drop start.

- renderer: _has_keyframe_boundary detection collapses the shutter to
  a single sample when a boundary falls in the window; opacity only
  blends when the layer actually moved (static layers keep end-frame
  opacity verbatim under temporal blend)
- animator: symmetric bg-fade dip centred on each shot boundary
  (frac = dist/SPAN so boundary frame is at the dip floor, span edge
  eases back to full); lead-in keyframe at start-1 now carries
  REVEAL_FIRST_FRAME_OPACITY so the compositor's frame-1 sampling
  dims the first visible frame instead of flashing bright
- compositor: samples keyframes at frame_index - 1 so the lead-in
  pose is what the first visible frame reads
- gpu_rasterizer: removed leftover /tmp debug instrumentation

Verified: rendered Hodie1-refinedv3.psd to /tmp/hodie-verify-fix.mp4
(1566 frames, 30 fps, GPU). Frames 35/36/37, 115/116/117,
155/156/157 extracted and visually compared — the sharp double-image
overlay is gone at all three boundaries.

* Simplify `render` CLI to drop the `start` subcommand

- Collapse the single `render start` subcommand into a direct `render`
  command so the CLI surface is shorter and the one documented verb is
  no longer an artificial wrapper.
- Update usage/help text, error messages, and the install script quick
  start example to match the new invocation.
- Refresh CLI unit, integration, and error-envelope tests to assert the
  new `render -i ...` form and expected usage strings.

* deep-clean: apply approved SAFE/CAREFUL findings and D1/D2/D3/D5 decisions

* fix(scripting): raise ScriptingError instead of asserts in orchestrator dispatch

Replace the seven B101-flagged bare asserts introduced by the deep-clean
typed-payload refactor with explicit ScriptingError guards, matching the
codebase convention used by other orchestrators.

* Clean web formatting and thin animator and renderer seams

- Apply one wrapping and newline style across the TypeScript packages so reviews are not drowned in format noise.
- Own optional GPU rasterizer imports in the frame rasterizer instead of the renderer container.
- Leave the animator orchestrator as a seam that delegates manifest reads and timeline work.
- Drop the CLI command table that restated the dispatch contract.

* Refactor Scripting orchestrator to inject separate PSD input subsystem

- Split single `IScriptingProtocol` capability into two injected subsystems:
  `IPsdInputProtocol` (parse + validate PSD) and `IScriptingProtocol`
  (classify, timeline, manifest, orchestrate) per AES405-11
- Move GPU sentinel imports to module level in renderer container so
  `_gpu_render_frame` is bound at import time for wiring contract (AES205)
- Update container wiring and test mocks to provide both subsystem protocols

* Consolidate per-member protocol contracts into one module

- Merge the animator, compositor, renderer, and scripting capability
  protocols into each member's contract_*_protocol.py.
- Move shared value objects and re-exports alongside their protocols,
  and update all dependents to import from the single public surface.
- Reduce contract-file sprawl so each member boundary has one
  discoverable place for every published protocol.
- Add fx-hoodie.psd test fixture

New sample PSD for testing layer parsing and animation workflows.
- Feat extract mp4 frames (#552)

* I'll check the debug code in the gpu_rasterizer to understand what's staged there, since that looks problematic

I'll examine the staged diff more carefully, noting the debug writes in gpu_rasterizer, brush reveal changes, motion blur boundary detection, keyframe sampling shifts, opacity clamping, and motion blur opacity handling.

I have enough context now. The patch spans three distinct functional areas:

- **Animator:** persistent background layers (`animation_type: none`) now get opacity-dip keyframes at shot boundaries; brush/drag paths emit a lead-in keyframe one frame before the window
- **Compositor:** `_frame_keyframes` samples at `frame - 1` to adopt the lead-in pose (glide-in instead of teleport); brush reveal clamps `progress >= 1.0` through the frontier-copied alpha path (no completion pop)
- **Renderer:** motion-blur shutter detects keyframe boundaries (asymmetric per-segment velocity) and collapses to a single sample; opacity is only blended when the layer actually moved; a debug write to `/tmp` was added in `utility_gpu_rasterizer.py`

The `/tmp` debug block is clearly stray and should not be committed, but I'm asked to describe only the staged changes.

```
Smooth shot-boundary transitions in rendered output

- Animator: generate opacity-dip keyframes for persistent background layers
  at each shot boundary, and emit a 1-frame lead-in keyframe before the
  brush/drag reveal window so the first visible frame glides in from the
  layer's native or off-screen pose instead of teleporting onto screen
- Compositor: sample each layer's keyframe at frame-1 so the first visible
  frame adopts its lead-in pose, and render a fully-revealed progress >= 1.0
  through the frontier-copied alpha path to keep the completion frame
  contiguous with the last frontier frame
- Renderer: collapse the motion-blur shutter to a single sample when a
  keyframe boundary falls inside the window (asymmetric per-segment
  velocity), and only blend opacity when the layer actually moved so a
  short opacity dip is not smeared by the temporal pass

Note: the staged diff includes a stray debug write to /tmp/gpu_layer_dbg.txt
in utility_gpu_rasterizer.py that should be removed before committing.
```

* feat(cli): replace render/inspect/manifest with job-queue commands

- render now takes start with -i, returns the job ID immediately, and
  optionally waits for progress instead of blocking synchronously
- system queues new renders behind the active one and drains the queue on
  completion; list_runs now includes queued and active jobs
- job commands reduced to list/status/cancel, each addressing a run by --id
- drop the inspect/manifest verbs and legacy system/scripting/animator/
  compositor aliases so the CLI has one job-based surface
- add QUEUED to PipelineStage and QueuedJobVO, and expose GET_QUEUED_COUNT
- update the interactive studio help text to the new command syntax

* fix(renderer, animator, compositor): eliminate 1-frame shot-boundary glitch

The 3-sample shutter blend at keyframe boundaries was mixing the
previous frame's pose into the boundary frame, producing a sharp
double-image overlay at every brush-reveal / drag-and-drop start.

- renderer: _has_keyframe_boundary detection collapses the shutter to
  a single sample when a boundary falls in the window; opacity only
  blends when the layer actually moved (static layers keep end-frame
  opacity verbatim under temporal blend)
- animator: symmetric bg-fade dip centred on each shot boundary
  (frac = dist/SPAN so boundary frame is at the dip floor, span edge
  eases back to full); lead-in keyframe at start-1 now carries
  REVEAL_FIRST_FRAME_OPACITY so the compositor's frame-1 sampling
  dims the first visible frame instead of flashing bright
- compositor: samples keyframes at frame_index - 1 so the lead-in
  pose is what the first visible frame reads
- gpu_rasterizer: removed leftover /tmp debug instrumentation

Verified: rendered Hodie1-refinedv3.psd to /tmp/hodie-verify-fix.mp4
(1566 frames, 30 fps, GPU). Frames 35/36/37, 115/116/117,
155/156/157 extracted and visually compared — the sharp double-image
overlay is gone at all three boundaries.

* Simplify `render` CLI to drop the `start` subcommand

- Collapse the single `render start` subcommand into a direct `render`
  command so the CLI surface is shorter and the one documented verb is
  no longer an artificial wrapper.
- Update usage/help text, error messages, and the install script quick
  start example to match the new invocation.
- Refresh CLI unit, integration, and error-envelope tests to assert the
  new `render -i ...` form and expected usage strings.

* fix(animator): limit REVEAL_FIRST_FRAME_OPACITY to lead-in keyframe only

The lead-in keyframe at start-1 carries REVEAL_FIRST_FRAME_OPACITY (0.25)
so the compositor's frame-1 sampling dims the first visible frame.
The start-frame keyframe now stays at OPACITY_FULL (1.0) so subsequent
frames reach the GPU at full opacity, eliminating the 2-frame fade
regression on frames 37/38.

Updated unit_animator_paths and acceptance_fr002 tests to expect
start-frame opacity = 1.0 (not 0.25).

* chore: remove accidentally committed diff_analysis.py scratch script

This file was introduced by da8f25a1 and contains hardcoded /tmp
paths. It is not part of the repo and has been removed.

* Add --cpu/--gpu flags to render command for explicit raster backend selection

- Add mutually exclusive `--cpu` and `--gpu` flags to `psd-timelapse render` command
- Thread `raster_backend` through `RenderRequestVO` → `SystemContainer` → `RendererContainer`
- Explicit `--cpu` forces Pillow software rasterizer, skipping EGL probe
- Explicit `--gpu` forces GPU rasterizer and fails loudly if unavailable (no silent fallback)
- Auto mode (default) uses `PSD_RASTER_BACKEND` env var, then probes with CPU fallback
- Deferred pipeline now caches per-backend to avoid rebuild on backend switch
- Add tests for mutual exclusion, explicit CPU/GPU, and probe behavior

* Fix double-image artifact for animated mockup layers

- Snap brush/drag layers to the base depth plane so they share the same
  perspective anchor and scale as the base artwork.
- Keep DESIGN classification for animated layers to preserve reveal/clipping.
- Add differential render scripts to help diagnose frame and plane artifacts.

* I'll check the debug code in the gpu_rasterizer to understand what's staged there, since that looks problematic

I'll examine the staged diff more carefully, noting the debug writes in gpu_rasterizer, brush reveal changes, motion blur boundary detection, keyframe sampling shifts, opacity clamping, and motion blur opacity handling.

I have enough context now. The patch spans three distinct functional areas:

- **Animator:** persistent background layers (`animation_type: none`) now get opacity-dip keyframes at shot boundaries; brush/drag paths emit a lead-in keyframe one frame before the window
- **Compositor:** `_frame_keyframes` samples at `frame - 1` to adopt the lead-in pose (glide-in instead of teleport); brush reveal clamps `progress >= 1.0` through the frontier-copied alpha path (no completion pop)
- **Renderer:** motion-blur shutter detects keyframe boundaries (asymmetric per-segment velocity) and collapses to a single sample; opacity is only blended when the layer actually moved; a debug write to `/tmp` was added in `utility_gpu_rasterizer.py`

The `/tmp` debug block is clearly stray and should not be committed, but I'm asked to describe only the staged changes.

```
Smooth shot-boundary transitions in rendered output

- Animator: generate opacity-dip keyframes for persistent background layers
  at each shot boundary, and emit a 1-frame lead-in keyframe before the
  brush/drag reveal window so the first visible frame glides in from the
  layer's native or off-screen pose instead of teleporting onto screen
- Compositor: sample each layer's keyframe at frame-1 so the first visible
  frame adopts its lead-in pose, and render a fully-revealed progress >= 1.0
  through the frontier-copied alpha path to keep the completion frame
  contiguous with the last frontier frame
- Renderer: collapse the motion-blur shutter to a single sample when a
  keyframe boundary falls inside the window (asymmetric per-segment
  velocity), and only blend opacity when the layer actually moved so a
  short opacity dip is not smeared by the temporal pass

Note: the staged diff includes a stray debug write to /tmp/gpu_layer_dbg.txt
in utility_gpu_rasterizer.py that should be removed before committing.
```

* feat(cli): replace render/inspect/manifest with job-queue commands

- render now takes start with -i, returns the job ID immediately, and
  optionally waits for progress instead of blocking synchronously
- system queues new renders behind the active one and drains the queue on
  completion; list_runs now includes queued and active jobs
- job commands reduced to list/status/cancel, each addressing a run by --id
- drop the inspect/manifest verbs and legacy system/scripting/animator/
  compositor aliases so the CLI has one job-based surface
- add QUEUED to PipelineStage and QueuedJobVO, and expose GET_QUEUED_COUNT
- update the interactive studio help text to the new command syntax

* Simplify `render` CLI to drop the `start` subcommand

- Collapse the single `render start` subcommand into a direct `render`
  command so the CLI surface is shorter and the one documented verb is
  no longer an artificial wrapper.
- Update usage/help text, error messages, and the install script quick
  start example to match the new invocation.
- Refresh CLI unit, integration, and error-envelope tests to assert the
  new `render -i ...` form and expected usage strings.

* fix(animator): limit REVEAL_FIRST_FRAME_OPACITY to lead-in keyframe only

The lead-in keyframe at start-1 carries REVEAL_FIRST_FRAME_OPACITY (0.25)
so the compositor's frame-1 sampling dims the first visible frame.
The start-frame keyframe now stays at OPACITY_FULL (1.0) so subsequent
frames reach the GPU at full opacity, eliminating the 2-frame fade
regression on frames 37/38.

Updated unit_animator_paths and acceptance_fr002 tests to expect
start-frame opacity = 1.0 (not 0.25).

* chore: remove accidentally committed diff_analysis.py scratch script

This file was introduced by da8f25a1 and contains hardcoded /tmp
paths. It is not part of the repo and has been removed.

* Add --cpu/--gpu flags to render command for explicit raster backend selection

- Add mutually exclusive `--cpu` and `--gpu` flags to `psd-timelapse render` command
- Thread `raster_backend` through `RenderRequestVO` → `SystemContainer` → `RendererContainer`
- Explicit `--cpu` forces Pillow software rasterizer, skipping EGL probe
- Explicit `--gpu` forces GPU rasterizer and fails loudly if unavailable (no silent fallback)
- Auto mode (default) uses `PSD_RASTER_BACKEND` env var, then probes with CPU fallback
- Deferred pipeline now caches per-backend to avoid rebuild on backend switch
- Add tests for mutual exclusion, explicit CPU/GPU, and probe behavior

* Fix double-image artifact for animated mockup layers

- Snap brush/drag layers to the base depth plane so they share the same
  perspective anchor and scale as the base artwork.
- Keep DESIGN classification for animated layers to preserve reveal/clipping.
- Add differential render scripts to help diagnose frame and plane artifacts.
- Rakaarwaky/feat extract mp4 frames (#554)

* I'll check the debug code in the gpu_rasterizer to understand what's staged there, since that looks problematic

I'll examine the staged diff more carefully, noting the debug writes in gpu_rasterizer, brush reveal changes, motion blur boundary detection, keyframe sampling shifts, opacity clamping, and motion blur opacity handling.

I have enough context now. The patch spans three distinct functional areas:

- **Animator:** persistent background layers (`animation_type: none`) now get opacity-dip keyframes at shot boundaries; brush/drag paths emit a lead-in keyframe one frame before the window
- **Compositor:** `_frame_keyframes` samples at `frame - 1` to adopt the lead-in pose (glide-in instead of teleport); brush reveal clamps `progress >= 1.0` through the frontier-copied alpha path (no completion pop)
- **Renderer:** motion-blur shutter detects keyframe boundaries (asymmetric per-segment velocity) and collapses to a single sample; opacity is only blended when the layer actually moved; a debug write to `/tmp` was added in `utility_gpu_rasterizer.py`

The `/tmp` debug block is clearly stray and should not be committed, but I'm asked to describe only the staged changes.

```
Smooth shot-boundary transitions in rendered output

- Animator: generate opacity-dip keyframes for persistent background layers
  at each shot boundary, and emit a 1-frame lead-in keyframe before the
  brush/drag reveal window so the first visible frame glides in from the
  layer's native or off-screen pose instead of teleporting onto screen
- Compositor: sample each layer's keyframe at frame-1 so the first visible
  frame adopts its lead-in pose, and render a fully-revealed progress >= 1.0
  through the frontier-copied alpha path to keep the completion frame
  contiguous with the last frontier frame
- Renderer: collapse the motion-blur shutter to a single sample when a
  keyframe boundary falls inside the window (asymmetric per-segment
  velocity), and only blend opacity when the layer actually moved so a
  short opacity dip is not smeared by the temporal pass

Note: the staged diff includes a stray debug write to /tmp/gpu_layer_dbg.txt
in utility_gpu_rasterizer.py that should be removed before committing.
```

* feat(cli): replace render/inspect/manifest with job-queue commands

- render now takes start with -i, returns the job ID immediately, and
  optionally waits for progress instead of blocking synchronously
- system queues new renders behind the active one and drains the queue on
  completion; list_runs now includes queued and active jobs
- job commands reduced to list/status/cancel, each addressing a run by --id
- drop the inspect/manifest verbs and legacy system/scripting/animator/
  compositor aliases so the CLI has one job-based surface
- add QUEUED to PipelineStage and QueuedJobVO, and expose GET_QUEUED_COUNT
- update the interactive studio help text to the new command syntax

* fix(renderer, animator, compositor): eliminate 1-frame shot-boundary glitch

The 3-sample shutter blend at keyframe boundaries was mixing the
previous frame's pose into the boundary frame, producing a sharp
double-image overlay at every brush-reveal / drag-and-drop start.

- renderer: _has_keyframe_boundary detection collapses the shutter to
  a single sample when a boundary falls in the window; opacity only
  blends when the layer actually moved (static layers keep end-frame
  opacity verbatim under temporal blend)
- animator: symmetric bg-fade dip centred on each shot boundary
  (frac = dist/SPAN so boundary frame is at the dip floor, span edge
  eases back to full); lead-in keyframe at start-1 now carries
  REVEAL_FIRST_FRAME_OPACITY so the compositor's frame-1 sampling
  dims the first visible frame instead of flashing bright
- compositor: samples keyframes at frame_index - 1 so the lead-in
  pose is what the first visible frame reads
- gpu_rasterizer: removed leftover /tmp debug instrumentation

Verified: rendered Hodie1-refinedv3.psd to /tmp/hodie-verify-fix.mp4
(1566 frames, 30 fps, GPU). Frames 35/36/37, 115/116/117,
155/156/157 extracted and visually compared — the sharp double-image
overlay is gone at all three boundaries.

* Simplify `render` CLI to drop the `start` subcommand

- Collapse the single `render start` subcommand into a direct `render`
  command so the CLI surface is shorter and the one documented verb is
  no longer an artificial wrapper.
- Update usage/help text, error messages, and the install script quick
  start example to match the new invocation.
- Refresh CLI unit, integration, and error-envelope tests to assert the
  new `render -i ...` form and expected usage strings.

* fix(animator): limit REVEAL_FIRST_FRAME_OPACITY to lead-in keyframe only

The lead-in keyframe at start-1 carries REVEAL_FIRST_FRAME_OPACITY (0.25)
so the compositor's frame-1 sampling dims the first visible frame.
The start-frame keyframe now stays at OPACITY_FULL (1.0) so subsequent
frames reach the GPU at full opacity, eliminating the 2-frame fade
regression on frames 37/38.

Updated unit_animator_paths and acceptance_fr002 tests to expect
start-frame opacity = 1.0 (not 0.25).

* chore: remove accidentally committed diff_analysis.py scratch script

This file was introduced by da8f25a1 and contains hardcoded /tmp
paths. It is not part of the repo and has been removed.

* Add --cpu/--gpu flags to render command for explicit raster backend selection

- Add mutually exclusive `--cpu` and `--gpu` flags to `psd-timelapse render` command
- Thread `raster_backend` through `RenderRequestVO` → `SystemContainer` → `RendererContainer`
- Explicit `--cpu` forces Pillow software rasterizer, skipping EGL probe
- Explicit `--gpu` forces GPU rasterizer and fails loudly if unavailable (no silent fallback)
- Auto mode (default) uses `PSD_RASTER_BACKEND` env var, then probes with CPU fallback
- Deferred pipeline now caches per-backend to avoid rebuild on backend switch
- Add tests for mutual exclusion, explicit CPU/GPU, and probe behavior

* Fix double-image artifact for animated mockup layers

- Snap brush/drag layers to the base depth plane so they share the same
  perspective anchor and scale as the base artwork.
- Keep DESIGN classification for animated layers to preserve reveal/clipping.
- Add differential render scripts to help diagnose frame and plane artifacts.

* I'll check the debug code in the gpu_rasterizer to understand what's staged there, since that looks problematic

I'll examine the staged diff more carefully, noting the debug writes in gpu_rasterizer, brush reveal changes, motion blur boundary detection, keyframe sampling shifts, opacity clamping, and motion blur opacity handling.

I have enough context now. The patch spans three distinct functional areas:

- **Animator:** persistent background layers (`animation_type: none`) now get opacity-dip keyframes at shot boundaries; brush/drag paths emit a lead-in keyframe one frame before the window
- **Compositor:** `_frame_keyframes` samples at `frame - 1` to adopt the lead-in pose (glide-in instead of teleport); brush reveal clamps `progress >= 1.0` through the frontier-copied alpha path (no completion pop)
- **Renderer:** motion-blur shutter detects keyframe boundaries (asymmetric per-segment velocity) and collapses to a single sample; opacity is only blended when the layer actually moved; a debug write to `/tmp` was added in `utility_gpu_rasterizer.py`

The `/tmp` debug block is clearly stray and should not be committed, but I'm asked to describe only the staged changes.

```
Smooth shot-boundary transitions in rendered output

- Animator: generate opacity-dip keyframes for persistent background layers
  at each shot boundary, and emit a 1-frame lead-in keyframe before the
  brush/drag reveal window so the first visible frame glides in from the
  layer's native or off-screen pose instead of teleporting onto screen
- Compositor: sample each layer's keyframe at frame-1 so the first visible
  frame adopts its lead-in pose, and render a fully-revealed progress >= 1.0
  through the frontier-copied alpha path to keep the completion frame
  contiguous with the last frontier frame
- Renderer: collapse the motion-blur shutter to a single sample when a
  keyframe boundary falls inside the window (asymmetric per-segment
  velocity), and only blend opacity when the layer actually moved so a
  short opacity dip is not smeared by the temporal pass

Note: the staged diff includes a stray debug write to /tmp/gpu_layer_dbg.txt
in utility_gpu_rasterizer.py that should be removed before committing.
```

* feat(cli): replace render/inspect/manifest with job-queue commands

- render now takes start with -i, returns the job ID immediately, and
  optionally waits for progress instead of blocking synchronously
- system queues new renders behind the active one and drains the queue on
  completion; list_runs now includes queued and active jobs
- job commands reduced to list/status/cancel, each addressing a run by --id
- drop the inspect/manifest verbs and legacy system/scripting/animator/
  compositor aliases so the CLI has one job-based surface
- add QUEUED to PipelineStage and QueuedJobVO, and expose GET_QUEUED_COUNT
- update the interactive studio help text to the new command syntax

* Simplify `render` CLI to drop the `start` subcommand

- Collapse the single `render start` subcommand into a direct `render`
  command so the CLI surface is shorter and the one documented verb is
  no longer an artificial wrapper.
- Update usage/help text, error messages, and the install script quick
  start example to match the new invocation.
- Refresh CLI unit, integration, and error-envelope tests to assert the
  new `render -i ...` form and expected usage strings.

* fix(animator): limit REVEAL_FIRST_FRAME_OPACITY to lead-in keyframe only

The lead-in keyframe at start-1 carries REVEAL_FIRST_FRAME_OPACITY (0.25)
so the compositor's frame-1 sampling dims the first visible frame.
The start-frame keyframe now stays at OPACITY_FULL (1.0) so subsequent
frames reach the GPU at full opacity, eliminating the 2-frame fade
regression on frames 37/38.

Updated unit_animator_paths and acceptance_fr002 tests to expect
start-frame opacity = 1.0 (not 0.25).

* chore: remove accidentally committed diff_analysis.py scratch script

This file was introduced by da8f25a1 and contains hardcoded /tmp
paths. It is not part of the repo and has been removed.

* Add --cpu/--gpu flags to render command for explicit raster backend selection

- Add mutually exclusive `--cpu` and `--gpu` flags to `psd-timelapse render` command
- Thread `raster_backend` through `RenderRequestVO` → `SystemContainer` → `RendererContainer`
- Explicit `--cpu` forces Pillow software rasterizer, skipping EGL probe
- Explicit `--gpu` forces GPU rasterizer and fails loudly if unavailable (no silent fallback)
- Auto mode (default) uses `PSD_RASTER_BACKEND` env var, then probes with CPU fallback
- Deferred pipeline now caches per-backend to avoid rebuild on backend switch
- Add tests for mutual exclusion, explicit CPU/GPU, and probe behavior

* Fix double-image artifact for animated mockup layers

- Snap brush/drag layers to the base depth plane so they share the same
  perspective anchor and scale as the base artwork.
- Keep DESIGN classification for animated layers to preserve reveal/clipping.
- Add differential render scripts to help diagnose frame and plane artifacts.

* Fix PBO readback to copy the current frame and fall back on map errors

The prior triple-buffer mapped the previous slot, so readback lagged one
frame and returned stale pixels. The caller already issues glFinish(), so
map the slot just written. Catch GLError from glMapBufferRange (err 1282
on surfaceless EGL) and disable the ring instead of aborting the render,
and copy the flipped pixels before unmap while the mapping is still valid.

* Restore GL FBO binding after FBO-accumulation and blend passes

The GPU motion-blur accumulation path left the frame buffer bound to the
uint8 sample FBO after the readback/resolve step. A subsequent normal
render_frame or render_batch_np then drew into that stale sample FBO
instead of the default framebuffer, compositing over the last accumulated
image and producing the double-hoodie ghost on shutter-boundary frames.

- render_batch_accumulated: rebind the default framebuffer in the finally
  block so the next draw targets FBO 0.
- run_blend_shader_pass: restore the caller's FBO and deterministic
  blend/depth state after the shader draw; import the GL symbols used by
  that restoration (glEnable, glBlendFunc, glDepthFunc, GL_LEQUAL).

* Set REVEAL_FIRST_FRAME_OPACITY to 1.0 to remove the frame-3 dimming

The 0.25 lead-in opacity dimming on the first on-screen frame of a
drag/brush reveal was visible as a semi-transparent hoodie on MP4 frame 3
(the compositor samples keyframes at frame-1, so the dimmed lead-in
keyframe lands on the second visible frame). The positional glide-in
already softens the spawn; the bg-fade crossfade handles the shot
boundary independently. Bumping the constant to 1.0 removes the
perceivable opacity drop without affecting the motion path.
- Align camera focus with drag entrance direction (#558)

* Align camera focus dive with drag entrance direction

- Derive the lead-in focus from source_direction instead of a fixed
  downward offset, so the camera leads drag entrances on-screen.
- Scale the offset to layer height and cover top/bottom/center cases.

* Fix camera motion alignment for layered camera targets

- Lead the camera toward the layer's source edge instead of holding
  center so motion tracks the subject rather than feeling stuck
- Scale both vertical and horizontal lead offsets by the layer
  footprint so small layers get a subtle lead and large layers a
  clear one
- Apply easing on the horizontal axis as well, so center-anchored
  directions no longer snap

* Fix brush ring alignment in interaction UI

- Enlarge the sprite buffer from +8 to +16 px so the ring fits within bounds
- Draw a single crisp circle outline instead of nested ellipses, scaling ring width with radius so it reads as the brush frontier rather than a solid disc
- Shift the white ring inward by a third of the radius and center dot to 3 px to better align with the visible brush edge

* Fix camera motion alignment in debug mockup frames

- Overlay interaction UI (cursor/brush sprite) on debug mockup frames to match the production compositor's overlay path
- Build sprite scene layers with the camera plane's world scale so cursor/brush stay anchored correctly across camera motion
- Extend DebugCursorFrameRequestVO with scene_frame and cursor/brush sprite fields to carry the overlay state

* fix(lint): remove unused InteractionSpriteVO TYPE_CHECKING import

* Anchor interaction sprites to camera and simplify brush ring

- Project cursor and brush screen positions onto the z=100 plane using the current camera so overlays track the artwork during camera motion instead of staying fixed to the frame origin.
- Replace the dual black/white brush ring with a thin gray outline and center dot scaled to the brush radius for a lighter, clearer cursor.

* fix(lint): drop now-unused TYPE_CHECKING typing import

* Make the interaction cursor ring thinner and darker

- The ring was scaled at radius/10 and drawn in light gray, which made
  the cursor overlay heavy and distracting over layer content.
- Scale it at radius/22 and use a darker gray so the cursor stays
  readable without obscuring the artwork beneath it.
## [1.6.0] - 2026-12-10

### Added

- *(renderer)* GPU-native overlay/color_burn blend pass (#523)

### Other

- Debug member split (#521)

