# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.5.0] - 2026-12-09

### Added

- FX-layer support end-to-end (detect, blend, mask, verify) (#504)

### Fixed

- Carry image_data through transform helpers, write layer PNGs to disk (#508)
- Implement 9 review/3 compositor findings (BE-001..BE-010) (#513)
- *(compositor)* Correct blend math and black edges for FX layers (#515)

### Other

- B10a4845 final (#506)

* feat(scripting): classify [FX]n layers as static (RevealStyleVO.NONE)

Add the is_fx_layer predicate in a new shared utility module and insert the
FX branch as the first check in classify_layer so [FX]n layers are classified
as always-on with no motion, before the proportion-based BRUSH/DRAG decision.

* test(scripting): address PR1 review findings

Add dedicated shared unit test for is_fx_layer (positive [FX]1-6, negatives,
normalization) and move the animated-texture guard to the shared test using
RevealStyleVO.NONE. Tighten the standard-element regression to exact
expectations and pin FX-before-BOTTOM precedence. Extract _fx_result() to
match the existing helper pattern; consolidate the _layer test factory;
move __all__ to module top; document the predicate's scope.

Closes open PR1 review issues (exec-review-1.md).

* style(shared): place __all__ at module bottom to match sibling convention

Round-2 re-review found the new utility_common_layer_name.py was the only
modules/shared/src/common/utility_common_*.py file with a top-of-file
__all__; all five siblings place it at the bottom.

* feat(scripting): read real blend mode + mask, carry through LayerVO/Manifest

Replace the hardcoded "norm" blend mode with the real psd-tools value and
carry it, plus a new FX-gated layer-mask marker, through PsdLayerDataVO ->
LayerVO -> LayerManifest so downstream (PR3/PR4) can apply them.

- psdtools_adapter: _blend_mode_key table + _mask_texture_path helper
- taxonomy_scripting_vo: PsdLayerDataVO/LayerVO.mask_texture_path,
  ManifestContextVO.blend_modes/mask_paths
- taxonomy_manifest_vo: LayerManifest.blend_mode + mask_texture_path
- scripting manifest writer + protocols + orchestrator + runner: thread
  layer_blend_modes / layer_mask_mappings through generate_manifest
- animator manifest writer: backward-compatible deserialisation defaults
- tests: blend-key round-trips + manifest carry-through

* fix(scripting): read psd-tools blend tag from BlendMode.value (bytes), not .key

psd_tools.constants.BlendMode is a bytes-backed Enum whose 4-byte PSD tag
is the enum's .value (e.g. b"mul "); it exposes no .key attribute. The
initial adapter helper used getattr(bm, "key", "norm") and therefore
returned "normal" for every layer, silently dropping the whole blend-mode
feature. Read .value (bytes), decode, look up the exact 4-byte tag, and
fall back to a stripped lookup. Update the blend-mapping unit test to
carry a bytes .value stand-in.

* fix(scripting): call Mask.has_real() as a method; add mask-path tests

psd-tools Mask.has_real is a method, not a property; the initial guard
grabbed the method object (always truthy) so the "real mask" check never
fired. Call it (guarded for stand-ins that lack the method). Also drop the
sanitize_name(...) or "" tautology. Add TestMaskTexturePath covering the
FX-only gate and the has_real()/disabled branches (regression guard).

* test(scripting): address PR2 review findings

Fix round-1 review issues on the blend/mask carry-through PR:

- #1 make _mask_texture_path reject missing/property-False has_real
- #2 extract _blend_mode_key + table to psdtools helpers (fix AES403)
- #3 restore __all__ = [CapabilitiesPsdToolsAdapter]
- #4 guard BlendMode(dto.blend_mode_key) with try/except ValueError
- #5 validate new fields in animator _deserialize_layer (fail fast)
- #6-#8,#18 adapter regression tests (stub-DTO carry-through, bare-object
  and property-False has_real, unmapped dissolve tag spot-check)
- #9-#13,#15,#19,#20,#21,#23,#24 simplification + suggestion/nit fixes

Wontfix (out of scope): #14 (PR3 renderer guard), #16 (schema versioning),
#17 (moot after #10), #22 (documented in orchestrator docstring).

* feat(compositor): apply mask texture in scene layer construction

PR3 of b10a4845: wire mask_texture_path / blend_mode through
CapabilitiesDesignMockup._plane_layer so base planes carry the manifest's
mask marker resolved against the scene texture directory, and guard
apply_mask_and_opacity against a dangling marker (missing sidecar PNG) by
degrading to "no mask" with a warning instead of raising FileNotFoundError.

- _plane_layer passes blend_mode and a concrete mask_texture_path
  (texture_dir / marker) into the SceneLayer constructor;
  _revealed_plane_layer / _base_plane_layer already re-threaded the
  fields from the base plane, so no further compositor changes were
  needed and utility_camera_framing.py stays untouched.
- apply_mask_and_opacity now checks the mask file exists before opening;
  a missing sidecar logs a warning and leaves the layer pixels unchanged.
- test_mask_application.py pins the map_layers wiring (marker ->
  concrete path, blend_mode passthrough) and the three mask-application
  paths: present sidecar clamps alpha, missing sidecar passes through,
  None mask is a no-op.

* fix(compositor,shared): resolve PR3 review issues #1-#4

- Dedupe mask-degradation warnings (HIGH): a module-level warned-set keyed
  by (kind, path) so a broken sidecar logs once, not once per frame.
- Guard corrupt mask PNGs (MEDIUM): wrap Image.open in try/except OSError
  (covers UnidentifiedImageError + truncated mid-stream reads) and degrade
  to no-mask like the missing-file path.
- Add composition-order test (MEDIUM): pins min(layer_alpha, mask)*opacity
  over the wrong (layer*opacity) min mask order; red-capable.
- Null-coalesce blend_mode (MEDIUM): str(... or "normal") so an explicit
  null in the manifest yields "normal", not the string "None"; add test.
- Record _warn_mask_degradation in the taxonomy helper-debt ratchet.

* fix(compositor): resolve AES403 block-order + AES103 test-prefix from lint scan

* feat(renderer, shared): backend-aware blend-mode compositing (PR4)

GPU path: add _set_layer_blend_state to utility_gpu_rasterizer.py that
maps per-layer blend_mode to the correct glBlendFunc factor pair:
  normal  -> (GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)  [unchanged]
  multiply-> (GL_DST_COLOR, GL_ZERO)
  screen  -> (GL_ONE_MINUS_SRC_COLOR, GL_SRC_COLOR)

overlay and color_burn are not expressible with plain glBlendFunc
factors on a GL 3.3 core context. The targeted CPU fallback reads the
current default framebuffer, runs the shared _blend_nonnormal CPU
composite, and re-uploads the result as a fresh texture bound for the
layer draw. The extension probe (_gl_context_has_arb_blend_func_extended)
uses functools.lru_cache so GL queries run exactly once per context.

CPU path: add _blend_nonnormal to utility_software_rasterizer.py:
  multiply / screen -> PIL.ImageChops.multiply / ImageChops.screen
  overlay / color_burn -> hand-rolled per-pixel Photoshop formula,
    premultiplied-alpha aware, composited over the destination.
_rasterize_visible_layer dispatches to _blend_nonnormal when
layer.blend_mode != "normal"; the "normal" path is unchanged.

Tests:
  modules/renderer/tests/test_gpu_blend_modes.py (11 tests)
  modules/compositor/tests/test_fx_blend_composite.py (8 tests)

No new runtime flag: backend selection remains in
root_renderer_container._select_raster_backend as before.

* fix(renderer): resolve PR4 review issues #1/#6/#8 + lint #1/#2 + user #1

Fix-before-merge issues:
- general #1: _set_layer_blend_state now takes fbo_id param; the CPU
  composite reads the bound FBO (0 for default, _sample_fbo_id for
  motion-blur) instead of unconditionally the default framebuffer.
- general #6: the clobbering glBlendFunc in render_batch_interp was
  removed; all 4 call sites now run the fixed glBlendFunc BEFORE
  _set_layer_blend_state, so per-layer blend factors survive to the draw.
- general #8: the CPU composite now warps the layer's pixels into
  full-canvas coordinates via _project_layer_corners +
  layer_model_matrix (the same math the GL draw path uses) instead of
  resizing the layer to the whole frame.
- lint #1 (AES201 CRIT): moved shared blend math to
  taxonomy_compositor_blend_vo and warp math to taxonomy_renderer_warp_vo
  (both taxonomy VOs in modules/shared); the renderer utility now imports
  taxonomy (legal per the import matrix row 5) instead of a peer utility.
  The extracted blend-state + FBO-accumulation helpers live in
  taxonomy_renderer_blend_vo / taxonomy_renderer_fbo_accum_vo (namespace
  class pattern, matching taxonomy_renderer_gl_vo / taxonomy_renderer_fbo_vo).
- lint #2 (AES301 HIGH): utility_gpu_rasterizer is back under the 1000-line
  threshold (806 lines) after the extraction.
- user #1: added a render-start log line, CLI USAGE note, and FRD bullet
  documenting the overlay/color_burn CPU composite path and the
  PSD_RASTER_BACKEND=cpu escape hatch.

Lower-priority issues resolved in the same commit:
- lint #3/#4: renamed test_gpu_blend_modes.py → unit_gpu_blend_modes.py
  and test_fx_blend_composite.py → unit_fx_blend_composite.py (AES103).
- simplicity #5: the @lru_cache was already dropped; the keyed _ext_cache
  is the sole store (addresses the cross-context staleness bug).

wontfix (documented in review files):
- general #4: unknown blend mode → color_burn on CPU path (closed-set keys)
- simplicity #1: dual cache (already addressed by the lru_cache removal)
- simplicity #2: hybrid over-engineered (scoped fix is correct)
- simplicity #3: _CPU_FALLBACK_MODES naming (documents intended end-state)
- test #1: no FBO-site integration test (requires live EGL; deferred)
- test #4: unknown-mode GPU/CPU asymmetry (same root as general #4)
- user #2: unbounded perf cliff (escape hatch documented in user #1)
- user #3: no live-preview hint (covered by render-start log line)

All gates pass: lint-arwaky-cli scan . (0 violations),
pytest renderer/compositor/shared (302 passed),
ruff check (All checks passed), bandit (No issues identified).

* test(compositor): end-to-end FX-layer manifest verification on Hodie1 fixture (PR5)

Adds integration_fxf_layer_manifest.py, which drives the real
ScriptingContainer pipeline (psd-tools adapter -> classifier -> timeline
calculator -> manifest writer) over fixtures/Hodie1-refinedv3.psd and
asserts the PR1-PR4 FX-layer manifest contract: every [FX]n layer is
static (animation_type="none"), spans the full timeline, carries a
closed-set blend_mode, and no FX layer emits a mask_texture_path (the
actual PSD has has_real()=False on every [FX]n mask, contradicting the
plan doc's "[FX]6 carries a .png mask" claim). Regression guard: the
13 non-FX element layers still classify as brush/drag, with the bottom
background ("grunge copy 3") as the one static "none" element.

Fixture note: fixtures/*.psd is NOT gitignored (`.gitignore` has
`!fixtures/*.psd`), but the source PSD is 430MB — 55x the largest tracked
fixture (7.7MB sycan-front-shirt.psd) and there is no git-lfs. Committing
a 430MB binary would permanently bloat the repo. Per the PR5 spec ("prefer
the skip-guard approach either way and note your choice in the commit
message"), both tests carry a module-level skipif guard on the fixture's
presence; a developer drops Hodie1-refinedv3.psd into fixtures/ locally
("P5 drops ... first if missing") and the suite then runs. On a fresh
clone without the fixture, both tests skip cleanly, keeping CI green.

* fix(renderer): resolve mypy staticmethod/self errors in PR4-extracted blend+FBO VO files

* fix(compositor): defer SoftwareRasterizerAdapter import to avoid OpenGL crash at module load

The renderer package __init__ eagerly pulls in the GPU blend/FBO value objects,
which import OpenGL at module level. On headless CI runners with no EGL/GL
context this crashes the entire CLI import chain (root_cli_main_entry ->
CompositorContainer -> SoftwareRasterizerAdapter). The adapter is only needed
when building CapabilitiesDebugInspection, so load it inside that method.
Verified: CLI entrypoint now imports and runs with PSD_RASTER_BACKEND=cpu on
a display-less machine.

* fix: make CLI import chain work on headless (no-GL) hosts

- Stub GL symbols in `taxonomy_renderer_blend_vo.py` / `taxonomy_renderer_fbo_accum_vo.py` and expose `_gl_import_ok` so PyOpenGL import failures no longer crash at import time
- Drop re-exports from `compositor` and `renderer` package `__init__` modules to break the `agent_orchestrator → contract_aggregate` import cycle and avoid pulling OpenGL via `IFrameRasterizerProtocol`
- Defer `CompositorContainer` / `RendererContainer` imports in `SystemContainer._build_default_pipeline` so state-only commands (`job status`, `system status`, `--help`) never load the GL import chain
- Move the `CompositorContainer` import in `root_cli_main_entry.py` into `build_debug_command` for the same reason

* Sort renderer imports and FBO exports

- Reorder renderer container imports to satisfy isort grouping.
- Move `_gl_import_ok` into its sorted position in the FBO accum export list.
- Ignore .qwen-web-arwaky scratch directory

- Add .qwen-web-arwaky/ to .gitignore so local tooling artifacts stay out of the repo
- Fix non-normal blend warp and image_data drop in software rasterizer (#510)

Two bugs blocked single-frame debug renders of large PSDs:

1. Non-normal blend path in _rasterize_visible_layer passed the raw
   layer image (full document size, e.g. 5888x5639) directly to
   blend_nonnormal, which requires same-size inputs as the cropped
   canvas region (e.g. 780x748). This caused a numpy broadcast error.
   Fix: warp the layer into the destination bbox before blending,
   mirroring the perspective transform the normal-blend path already
   applies.

2. _revealed_plane_layer set image_data=peek_texture(...) which
   returns None when the LRU cache evicts the texture. The renderer
   then falls back to reading the PNG from disk, which can be
   truncated or missing. Fix: when peek_texture misses, fall back to
   the in-memory raw image from PSD extraction so the layer stays
   self-contained without a disk read.
- Fix 4 P0 gaps from static audit: manifest fallback, 9:16 gate, texture persistence, cursor asset required (#517)
## [1.4.5] - 2026-12-07

### Fixed

- *(aes)* Align FRD protocol counts and orchestrator subsystem counts (#494)
- *(compositor)* Align brush cursor sweep with reveal direction for horizontal layers (#496)
- *(compositor)* Increase active-layer zoom base from 1.6 to 2.5 (#498)
- *(compositor)* Make outro retreat diagonally instead of straight-back-then-slide (#500)

### Other

- Update sycan-front-shirt PSD fixture and add PNG
- Add script to flatten Hodie1.psd into flat-layer PSD

- Flattens three design panels into eight pixel-only top-level layers
- Bakes effects, masks, and blend modes into pixels so the pipeline
  can consume them without group support
- Writes a new file, leaving the original PSD untouched
