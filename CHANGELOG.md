# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.14.2] - 2026-12-28

### Added

- *(compositor)* Camera capability restoration, key-time pinning, three_d_layers guard (plan 80d801d3) (#741)

### Other

- Fix camera z inversion and align camera manifests (#744)

* Move uncommitted changes into new worktree

* refactor: centralize ECPROJ_FILE_NAME in compositor constant

Replace all hard-coded 'psd-timelapse.ecproj' strings in production code with
the centralized ECPROJ_FILE_NAME constant from taxonomy_compositor_constant.
This ensures single source of truth for the EffectCraft project filename.

Files changed:
- Add psd-compositor dependency to psd-job
- Use ECPROJ_FILE_NAME in job render, cli job command, and tui action
- Removed duplicate magic string literals

* fix(cli): use render-frame for single-frame debug render

The debug_render command previously spawned ,
which effectcraft-cli rejects (end must be after start). Use
 instead, which renders a single frame.

* Fix debug render help text

* refactor: simplify brush/drag manifests to sparse key points

- Add SimplePositionVO/SimpleKeyframeVO/SimpleLayerVO in animator VOs
- build_brush_manifest/build_drag_manifest now emit sparse keyframes (first/last only)
- manifest writer emits brush_layers/drag_layers as map keyed by layer name
- compositor parsers read the new shape (layer_id + keyframes[{frame,opacity,scale,position:{x,y,z}}])

* Fix camera pull-off during brush reveal lead-in

- Pin the lead-in hold keyframe at the layer bounds center instead of
  its off-screen source point, which was dragging the camera far away
  during the intro/hold.
- Track reveal_start from the manifest layer's visible_range and only
  adopt brush motion keyframes that fall at or after reveal_start - 1.

* fix(animator): brush-manifest must contain only brush layers

Filter build_brush_manifest by animation_type == "brush" (and
build_drag_manifest by "drag") so drag layers no longer leak into the
brush manifest (they were duplicated as motion keyframes). Add
regression test unit_build_brush_manifest_filter.

* refactor(camera): rename orbit phases to motion_track

The camera timeline phase names camera_orbit_start/camera_orbit_end are
renamed to camera_motion_track_start/camera_motion_track_end, matching
the motion track terminology. The camera manifest writer now emits the
new phase labels in each keyframe's camera_timeline field.

* refactor(camera): manifest carries only position; camera parented to 3D null

The camera manifest now emits each keyframe with only frame, camera_timeline
and position {x,y,z} — no zoom, point of interest, or orientation. The
compositor camera capability creates a 3D null (layer.newNull), creates
the Main Camera (layer.newCamera), links the camera to the null via
layer.setParent, and applies only position keyframes (transform/position)
on the null. The fake session learns layer.newNull and layer.setParent.
FRD docs updated to match.

* fix(camera): enable threeD switch on the null and camera layers

The camera capability now switches the created null and Main Camera
layers to threeD via the shared utility_effectcraft_three_d_camera
switch-on logic, so the 3D camera frames the design.

* Fix camera z-axis sign flip in manifest and compositor

- Negate z only when writing the animator capabilities manifest
- Pass compositor z value through unchanged instead of negating
- Update unit test expectations to match the corrected sign behavior

* Align camera projection with compositor's canvas fit and motion paths

- Frame the PSD canvas instead of layer bounds, matching the compositor's centered scale
- Track brush and drag motion via endpoint interpolation, replacing silk easing and per-layer drag geometry
- Add camera preroll timing and pass negative z through for shutter-interval consistency
- Clamp cursor position keys to the dragged layer's active range
- Update 3D whitelist to brush-only capsule layers and refresh FRD docs and tests

* z-invert: pass through manifest z and double camera zoom

- Compositor no longer negates the camera manifest z value before writing
  the null-layer position; z is applied as authored.
- Set Main Camera zoom to 3000 (2x the 50mm preset) for a closer framing.
- Animator serializes camera z as the negation of the computed distance.
- Add `debug render` command that builds the project and renders one frame.
- Update FRD, BACKLOG, DEBUGGING, and unit tests to match new behavior.

---------

Co-authored-by: Agent <agent@localhost>
Co-authored-by: raka <raka@local>
## [Unreleased]

### Added

- `keytime_pinning` integration test pair:
  - `prop_addkey_param_shape_sends_seconds_not_ticks` — always runs (Fake
    transport); asserts `prop.addKey` `time` params carry seconds
    (`frame / fps`), not ticks or 1e9-scaled values.
  - `prop_addkey_tick_value_on_disk_matches_seconds_conversion` — runs when
    `effectcraft-cli` is on PATH; pins the on-disk tick value to
    `round((frame / fps) × 254_016_000_000)`. Skips with a CI-visible log
    line when the CLI is unavailable; `scripts/ci.sh` installs the CLI so
    the test executes in the gate.
  - `drag_manifest_key_times_clamped_to_layer_active_range` — asserts every
    `prop.addKey` time for a PSD layer falls inside its active range
    `[in_sec, out_sec]`; cursor-overlay keys are not clamped.
  - `brush_manifest_key_times_clamped_to_layer_active_range` — same clamp
    assertion for the brush overlay path; the opacity hide-window keys
    follow the clamped frame span (0, in_f−1, out_f+1) and the brush-key
    opacity key sits at out_sec.

### Changed

- `session_apply_drag_manifest` and `session_apply_brush_manifest` now
  accept a `layer_active_ranges: &HashMap<String, (f64, f64)>` parameter;
  each `prop.addKey` time is clamped into that layer's `[in_sec, out_sec]`
  range before it is sent to the CLI. The cursor overlay (no
  `layer.timing`) and camera keys (Main Camera spans the whole comp) are
  intentionally unclamped.
- `scripts/ci.sh` installs `effectcraft-cli` (v0.27.0) when it is not on
  PATH, so the tick-pinning test runs in the gate.

## [1.14.1] - 2026-12-27

### Other

- Camera keyframe model: 4-struct sparse design (CameraState removed) (#732)
- Camera manifest pipeline refactor (#737)

* Camera manifest: emit CameraTimeline phases for human/AI readability

Add `camera_timeline` object to camera-manifest.json alongside the flat
`camera_keyframes` array. The new object exposes all five phase slots
(camera_intro, camera_orbit_start, camera_orbit_end, camera_transition,
camera_outro) with their start_frame/end_frame ranges and sparse
keyframes, plus the internal `animated` layer ranges, `final_end_frame`,
and `final_layer_range` — making the manifest self-documenting.

Changes:
- `CameraTimeline::classify_frame_to_phase` — widest-range-wins rule
  assigns each keyframe to its owning phase slot.
- `CameraTimeline::populate_phases` — fills the five phase `keyframes`
  from the flat, sorted keyframe list.
- `AnimatorManifestVO.camera_timeline` + `with_camera_timeline` builder.
- `camera_manifest_json` now emits `camera_timeline` when present.
- Runner populates the timeline and stores it on the VO.

All 355 tests pass; local CI gate (fmt + clippy + test) green.

* Camera manifest: label keyframes with CameraTimeline phase, fixed key order

Each `camera_keyframes` entry now carries a `camera_timeline` label naming
the owning CameraTimeline phase (camera_intro | camera_orbit_start |
camera_orbit_end | camera_transition | camera_outro), and the keys are
emitted in a fixed, human-readable order:

    frame, camera_timeline, camera_zoom, camera_pointofinterest,
    camera_position, camera_orientation

The previous nested `camera_timeline` object was dropped; the flat
`camera_keyframes` array is the single source, now self-annotated.

To preserve this non-alphabetical key order the workspace serde_json
dependency is built with the `preserve_order` feature (IndexMap-backed
maps). All 355 tests, clippy, and the local CI gate stay green.

* Relocate debug work dir to cwd .debug with per-stem subdirs and flat manifests (#734)

* chore: rename debug work dir .psd-timelapse-debug -> .debug

Flat layout next to input PSD: brush-manifest.json, camera-manifest.json, drag-manifest.json, animator-manifest.json, *.manifest.json, psd-timelapse.ecproj.

Ownership of the location:
- crates/cli/src/surface_debug_command.rs: debug_work_dir_from_path (single source for CLI debug subcommands)
- crates/tui/src/utility_tui_pipeline_paths.rs: pipeline_work_dir (mirror for TUI pipeline tab, AES404/DS-TUI-005)
- .gitignore: .debug/ ignore rule
- DEBUGGING.md: docs

The compositor crate takes work_dir as a parameter (CompositorRequestVO::prepare_scene) and writes psd-timelapse.ecproj inside it; callers (CLI, TUI, job) own the location.

* Move debug work dir to process cwd/.debug (absolute)

debug_work_dir_from_path and pipeline_work_dir now resolve .debug
relative to the process cwd and return an absolute path, so the flat
debug artifacts (animator/camera/brush/drag manifests,
psd-timelapse.ecproj, <stem>.manifest.json) land at <cwd>/.debug
instead of beside the input PSD.

- absolute resolution: EffectCraft mcp-stdio transport rejects
  relative write roots, so the work dir must be absolute.
- e2e helper: run_with_env renamed to run_with_env_cwd and now sets
  the child process's working directory to the temp fixture dir so
  .debug lands inside the test's temp dir rather than the harness cwd.
- TUI mirror (pipeline_work_dir) updated to the same cwd/absolute
  semantics to keep parity with the CLI debug surface.

* Per-stem debug work dirs: .debug/<psd-stem>/

debug_work_dir_from_path and pipeline_work_dir now add a
per-PSD-stem subdirectory under the cwd .debug root, so parallel
debugs of different PSDs (e.g. fixture-simple vs fixture-complex)
don't collide in one shared work dir.

Result: <cwd>/.debug/fixture-simple/{animator,camera,brush,drag}
manifests + psd-timelapse.ecproj, and <cwd>/.debug/fixture-complex/
the same for the complex fixture. Absolute cwd resolution is kept
so the mcp-stdio transport accepts the write roots.

* Compositor: write manifests flat into work_dir (drop manifest/ subdir)

prepare_scene no longer nests manifests under <work_dir>/manifest/.
The compositor writes scripting/camera/brush/drag/animator manifests
and the .ecproj directly into work_dir, matching the flat per-stem
debug layout (<cwd>/.debug/<psd-stem>/). A compositor unit test pins
the invariant: prepare_scene must not create a manifest/ subdir and
must keep all manifests flat.

* I'll review the staged changes to understand the full scope before composing the message

The staged changes consolidate camera-manifest construction into the animator's camera-projection capability. The main developer-visible change is a new `build_camera_manifest` entry point on `ICameraProjectionProtocol` that computes framing, sparse keyframes, the timeline, and the 3D-layer whitelist in one place — moving that logic out of the manifest writer (which previously recomputed the 3D set) and keeping the runner/writer agnostic.

Consolidate camera-manifest build into camera projection capability

- Add `build_camera_manifest` to `ICameraProjectionProtocol` so the whole camera payload (framing, sparse keyframes, timeline, 3D-layer whitelist) is computed in one place instead of being scattered across the runner and writer.
- Move the per-frame camera-state math (`compute_frame_camera_state`, spring easing, layer-transition blending) from the stateless utility into the capability, leaving only the low-level `camera_target_for_layer` geometry helper in `utility_animator_camera_projection`.
- Have `capabilities_manifest_writer` consume the authoritative `camera_three_d_layers` carried on `AnimatorManifestVO` rather than recomputing the 3D set, and add `CameraManifestBuildVO` to hold the built payload.

* Move camera-manifest pipeline into capabilities_animator_camera_projection (end-to-end)

- capabilities_animator_camera_projection.rs owns the whole camera
  computation: scene->output framing, sparse target-frame sampling,
  per-frame camera state math (intro/hold, layer tracking, layer-transition
  blending, outro settle), CameraTimeline derivation, and the authoritative
  3D-layer whitelist. Exposed through ICameraProjectionProtocol; the
  runner and manifest writer stay agnostic to how the numbers are produced.

- capabilities_animator_runner.rs is now agnostic: it only generates the
  per-layer keyframes (brush/drag paths) and delegates the camera concern
  to the injected ICameraProjectionProtocol. It does not know the framing
  math, sampling, or 3D whitelist.

- root_animator_container.rs wires CapabilitiesCameraProjection as a fourth
  dependency (writer, drag, brush, camera-projection).

- test files updated to pass the new fourth argument.

* Rename camera projection module to drop redundant "animator" prefix (#735)

- `capabilities_animator_camera_projection` is now `capabilities_camera_projection`
- Update `pub mod` / `pub use` paths in `lib.rs` and the import in `root_animator_container.rs`
- Refresh the doc reference in `utility_animator_camera_projection.rs`

* Add `build_brush_manifest` and manifest build VOs to animator

- Own the brush/drag manifest payload build in the animator protocols instead of the runner, keeping the runner agnostic to entry shape.
- Add `BrushManifestBuildVO` / `DragManifestBuildVO` and carry them on `AnimatorManifestVO` so the writer can serialise `brush-manifest.json` / `drag-manifest.json` without re-collecting per-layer entries.

* Refactor IAnimateBrushProtocol to use imported type aliases in signature

* Move brush/drag manifest building into the path capabilities

Delegates end-to-end manifest payload shaping from the runner to the brush and
drag path capabilities, keeping each layer's output shape where the keyframes
are produced:

- Add `build_brush_manifest` / `build_drag_manifest` to the path protocols:
  every layer with motion/drag keyframes becomes one `brush_layers` /
  `drag_layers` entry in the exact JSON shape `brush-manifest.json` and
  `drag-manifest.json` carry; returns `None` when there is nothing to write.
- Runner hands per-layer keyframes to each path capability and attaches the
  opaque build VOs (`BrushManifestBuildVO`, `DragManifestBuildVO`) to the
  manifest via new `with_*` builders; it no longer needs to know the entry
  shape.
- Manifest writer now serialises the pre-built entries it carries on the
  manifest instead of collecting them, erroring when nothing was built —
  matching pre-refactor behaviour.
- Update `contract_seam_animator` stubs to the new protocol surface.

* Refactor manifest writer to consume prebuilt brush/drag payloads

- Move brush/drag entry collection out of the writer into the
  path capabilities: writer now serialises pre-built payloads owned
  by BrushPathAnimator / DragPathAnimator instead of rebuilding
  entries from the manifest, keeping the runner and writer unaware of
  per-layer entry shape.
- Add `build_brush_manifest` to the seam test double and update
  manifest writer tests to exercise the prebuilt payload path,
  including error handling when the build is missing.
- Alphabetise capability module, import, and use declarations in
  animator crate.

* Remove collect_brush_entries and collect_drag_entries helpers

- These functions are no longer needed, so drop them from the shared manifest writer.

* fmt: apply cargo fmt to manifest writer tests and shared helpers

* Remove motion quality checks and fold manifest writer helpers into capability module

- Delete `utility_motion_quality` and drop the `motion_quality_issues` guard from the animator runner along with its tests
- Move all shared manifest serialization and path-resolution helpers from `utility_manifest_writer_shared` into `ManifestWriter` as associated functions, removing the shared module
- Convert free functions to `Self::` calls in the manifest writer and drop stale public re-exports from `lib.rs`

* Remove unused import and fix stray brace in manifest writer

* Move camera projection helpers into capabilities module

- `camera_target_for_layer` and `manifest_motion_keyframe` are single-consumer
  private to the camera projection capability; inline them as module-private
  functions in `capabilities_camera_projection.rs` and drop the public
  `utility_animator_camera_projection` module from the crate's public API.

* Rewrite animator FRD to reflect capability-domain architecture

- Replaces the flat, Python-parity framing with a single-orchestrator,
  five-protocol capability model (runner, brush, drag, camera, writer).
- Reorders and reshapes FRs around each capability domain, folding the old
  read/canvas-mapping requirements into the runner and writer FRs.
- Camera projection FR now owns the full camera-manifest build, sparse
  keyframe sampling, and 3D-layer whitelist; path easing curves are
  demoted to crate-level functions instead of a dedicated FR.
- Manifest writer FR covers strict ScriptingManifest validation plus
  camera/brush/drag sidecar writes with documented path resolution.
- Tightens edge cases, error propagation, and per-FR test/metric tables
  to match the new protocol boundaries.

* Remove unused keyframe_json helper from ManifestWriter

- The method was marked #[allow(dead_code)] and never called, so it was dead weight in the module.

* Fix camera projection bounds, 3D whitelist, and deterministic builds (#736)

* Fix camera projection bounds, 3D whitelist, and deterministic builds

- Preserve negative scene origins and layer bounds (i32) instead of clamping to zero
- Resolve 3D capsule whitelist from animator motion keyframes rather than the manifest layers array, which lacks that key
- Surface layer serialization failures as domain errors instead of silently degrading to empty objects
- Add sparse keyframe sampling at intro hold, transition-window, and outro-lead curve kinks; document the sparse-keyframe contract
- Switch transition weight blending from HashMap to Vec for byte-level reproducible output
- Extract magic zoom/drift/spring/transition numbers into named constants
- Use floor/hold semantics for manifest motion keyframe selection and lag the outro pan settle on the tracking frame
- Add unit tests covering whitelist emission, negative bounds, determinism, sparse kinks, dedup, and floor-hold selection

* Fix indentation and move animation_type_of helper out of three_d_layer_names

- Restore standard 4-space indentation that had been shifted one level
- Relocate the `animation_type_of` helper to its proper top-level position
- Move the doc comment for `three_d_layer_names` back to the function it documents

* Fix camera projection structure and remove dead helper

- Close the unclosed CapabilitiesCameraProjection impl block so the camera
  capability members and free helpers have correct module scope
- Make three_d_layer_names a proper associated fn resolving capsule motion
  from the animator keyframe map
- Move animation_type_of out of the impl so it stays a single shared parse
  site
- Drop the dead keyframe_json helper and its allow(dead_code) bypass from
  ManifestWriter

All 15 review findings (camera projection + manifest writer) are now
addressed; local CI and arch scan are green.

