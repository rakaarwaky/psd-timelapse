# Feature Backlog: Compositor

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-16

## Current Condition

- Done: FR-001..FR-005 shipped and green — `pytest modules/compositor -q` → 206 passed across the 16 committed test files at `8eb12a9` (2026-09-15), up from the 180 across 15 files at `fa19c37`, with orchestration and frame streaming covered by `unit_compositor_orchestrator.py`, `unit_compositor_frame_stream.py` and `unit_compositor_hardening.py`; 12 benchmark tests across 6 files run outside the gate since `7950553`. All 10 FRD Test Scenarios now carry named tests in [Scenario evidence](#scenario-evidence), and every row there cites a committed file. The 16th suite, `unit_compositor_photoshop_ui_shell.py` (26 tests), landed with the merged WP-07 shell and pins the palette tuples, chrome geometry and cache behaviour behind the Photoshop UI rows; the scenario rows above it still cite the 180-test run.
- In Progress: `COMP-06` — the cache-ownership and byte-budget work the merged plan schedules as X-M1/X-M2 under owner decision D3 (full AES refactor, per-class caches). Three slices landed (`569f10b`, `89b86ef`, and the shell slice that also closed the X-A4 `utility_photoshop_ui.py` split), the texture store and the renderer's `_PATH_PIXEL_CACHE` remain. `COMP-07` is the module's open P0.
- Blocked: None
- Next Action: Land the `COMP-07` guard fix with its twice-on-one-instance regression test, since three dashboard steps cannot be walked until it is green. Then byte-bound `utility_texture_registry._texture_store` behind a contract-owned store — the `COMP-06` census puts 1293.8 MiB of the 1298.0 MiB resident at frame 250 in that one LRU, so the "bounded texture memory" claim stays open until it is done. After that, automate the two proxies this module still only approximates — the Photoshop-chrome proportions and the bounded per-plane frame-to-frame delta behind "without jitter" — or record them as standing manual QA.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| COMP-FR-001 | FR-001 | Interaction UI capability | P0 | Done | `regression_compositor_interaction_overlay_coords.py` and `regression_compositor_interaction_overlay_tracking.py` green inside the 180-test run at `b8a624d`. | @raka | None | 2026-09-15 |
| COMP-FR-002 | FR-002 | Photoshop UI capability | P0 | Done | `unit_compositor_photoshop_ui_safe_area.py` and `regression_compositor_ui_screen_fixed.py` green inside the 206-test run at `8eb12a9`, which now also carries `unit_compositor_photoshop_ui_shell.py` over the merged WP-07 chrome. | @raka | None | 2026-09-15 |
| COMP-FR-003 | FR-003 | Design mockup capability | P0 | Done | `unit_compositor_design_mockup.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| COMP-FR-004 | FR-004 | Canvas mapping capability | P0 | Done | `unit_compositor_canvas_mapping.py` and `regression_compositor_ui_canvas_scaling.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| COMP-FR-005 | FR-005 | Camera projection capability | P0 | Done | `unit_compositor_camera_projection.py` green inside the 180-test run. | @raka | None | 2026-09-15 |
| P0-CURSOR | FR-001 | Cursor/brush tracking on the interaction overlay | P0 | Done | Merged into `develop` as PRs #44–#47 with CI green; tracking regression named in the `COMP-FR-001` row. | @raka | None | 2026-09-15 |
| P0-48 | FR-001 | Drag cursor rides the projected design center | P0 | Done | Was an open conflicting PR whose gates failed 41x on `develop`; reconciled and merged as `cd0e397` (PR #48, 2026-09-14) after 433/433 green on the merge branch. | @raka | None | 2026-09-14 |
| COMP-01 | § Test Scenarios | No FRD scenario carries individually recorded evidence | P0 | Done | All 10 scenarios mapped to named tests in [Scenario evidence](#scenario-evidence) and re-run green at `fa19c37`: 6 Automated, 4 Proxy or Proxy + Manual. The four — bottom-layer ordering, Photoshop proportions, the clipping wipe, and jitter — carry a proxy definition, and the last three also carry a manual visual QA checklist, in the same section. | @raka | None | 2026-09-15 |
| COMP-03 | FR-002 | Layer-name truncation has two owners | P3 | Done | Closed at `54648bb`: the layers-panel row renderer — `utility_photoshop_ui.py` then, `utility_photoshop_layers.py` since the X-A4 split — is now the single applier of the character cap, driven by `LAYER_NAME_MAX_CHARS`, and the pixel-width ellipsis cut stays display-only. `LayerName.display_name` and `LayerVO.display_name` no longer truncate — they trim whitespace — so the manifest carries the full PSD name. Locked by `unit_scripting_manifest_writer.py::TestManifestNameIsCanonical` (a 64-char name survives to `manifest.layers[].name`). | @raka | None | 2026-09-16 |
| COMP-04 | FR-002 | Thumbnail cache keys on `id()` of a borrowed image | P2 | Done | Closed at `79df868`: `_THUMBNAIL_CACHE` holds the source image alongside the thumbnail and a hit verifies `source is raw_image`, evicting and recomputing on an address-reuse mismatch, so a recycled id cannot serve another layer's thumbnail. Carries a regression test for the reuse path. | @raka | None | 2026-09-16 |
| COMP-05 | FR-002 | `photoshop_safe_area_geometry` returns inverted rects off the certified shape | P3 | Done | Closed at `cab4b9a`: `_layers_panel_bounds` sized the bottom panel from the canvas width, so on landscape or short layouts it overran the frame and lifted the panel top above the viewport top. The band is now capped against the output height through a new taxonomy constant, and `unit_compositor_photoshop_ui_safe_area.py` asserts non-inverted rects at (320, 480), (1920, 1080), (4000, 600) and (600, 4000). | @raka | None | 2026-09-16 |
| COMP-06 | § Non-functional Requirements | Raster caches are process-global and count-bounded but byte-unbounded (merged-plan X-M1/X-M2) | P1 | In Progress | Landed: the parsed-PSD cache is instance-owned at `569f10b`; the reveal and silhouette caches moved onto the design-mockup instance and gained byte budgets (`REVEAL_CACHE_MAX_BYTES` 128 MiB, `SILHOUETTE_CACHE_MAX_BYTES` 32 MiB) at `89b86ef`, with the `lru_store_bounded`/`raster_bytes`/`RasterLike` primitives placed in taxonomy because AES201 forbids a utility importing another utility. Measured (X-M2): 300-frame CPU render of `fixtures/sycan-front-shirt.psd` at 1080x1920@30, branch tip vs its base `70d6ddc` — 309.4 vs 319.4 ms/frame, peak RSS 1388.8 MiB on both, so no regression and no visible gain (the caches those slices bounded hold ≈25 MiB). A gc census of live PIL rasters over 250 frames localises the growth: at frame 250 RSS is 1298.0 MiB with 395 images holding 1181.9 MiB, of which `utility_texture_registry._texture_store` accounts for 1293.8 MiB across 512 entries (saturated at `TEXTURE_STORE_LIMIT` by frame 150 and flat after); `_PATH_PIXEL_CACHE` holds 0 entries (production binds a surface manager, so it is off the hot path), `_ROWS_CACHE` 6.3 MiB, `_static_shell_cache` 7.9 MiB, `_THUMBNAIL_CACHE` 8.5 MiB. Open: byte-bound the texture store — it needs a contract-owned store because AES201 also forbids a capability importing a capability, and it is shared by two capabilities plus the orchestrator — and the renderer's `_PATH_PIXEL_CACHE`. Landed after this row was first written: the four remaining shell caches (`_static_shell_cache`, `_ROWS_CACHE`, `_THUMBNAIL_CACHE`, `_ICON_FALLBACK_CACHE`) moved onto `CapabilitiesPhotoshopUI` as instance state and gained byte ceilings of 24 MiB / 32 MiB / 128 MiB / 1 MiB — the last of those was a plain uncapped dict — which takes the shell's worst-case raster retention from ~1.7 GiB plus an unbounded dict to 185 MiB per instance. | @raka | None | 2026-09-16 |
| COMP-07 | § Test Scenarios | A run that ends on an active stage bricks every later render in the process with `Pipeline already running` | P0 | Ready | Found during the merged-plan `X-T5` live walkthrough. Reproduced against one fresh `psd-api` (cpu backend, `fixtures/sycan-pants.psd`): the first `POST /api/renders` completes; the very next `POST` returns **HTTP 200 with a new run id** and that run then fails at `validating` with `message: "Pipeline already running"`, `current: 0`, `total: 0`. Every later request fails identically — after a completed run, after a failed run, at any point — for the lifetime of the process. Root cause: `_guard_idle_stage` (`agent_compositor_orchestrator.py:281`) refuses to start when `self._stage` is inside the active set `{VALIDATING, PLANNING, ANIMATING, COMPOSITING, ENCODING}`, but `self._stage` is observability state written only by `_emit_progress` and **never reset** — `_release_run` clears `_active`, not `_stage`, and the compositor emits no terminal stage of its own (`agent_system_orchestrator.py` emits `COMPLETED`). A finished or failed run therefore leaves the compositor parked on an active stage forever, so the guard's only live effect is to poison the next run: the actual one-video promise is already held by `_acquire_run` raising `RunReservationError`, which the API maps correctly to **HTTP 409 `ACTIVE_JOB_CONFLICT`** (verified in the same session, so AC-003 is intact). No test covers the guard — `"already running"` matches zero files under `modules/compositor/tests` and `modules/system/tests`, because every suite builds a fresh orchestrator and only a long-lived process keeps the stale stage. Fix shape to decide: guard on the reservation rather than the last reported stage, or reset `_stage` when the run releases without erasing the state the dashboard mirrors after a completed or cancelled run. Needs a regression test that renders twice on one orchestrator instance. Independently reproduced at `89b86ef` on a fresh `psd-api` (cpu backend, `fixtures/sycan-pants.psd`, 30 frames): run 1 `completed` with its mp4 and manifests; run 2 and run 3 were both accepted with HTTP 200 and `state: validating`, then terminal `failed` with `VALIDATION_FAILED` / `Pipeline already running` / `total_frames: 0`, and `/health` reported the same stuck state afterwards — so the brick is permanent for the process, not a race. | Unassigned | None | 2026-09-16 |

## Scenario evidence

Each [FRD Test Scenario](FRD.md#test-scenarios) mapped to the test that carries it. `Kind`:
Automated — a named test asserts the scenario; Proxy — a named test asserts a measurable stand-in
for the scenario's claim; Manual — a human must check it; Gap — nothing asserts it.
`Last verified` pins the commit whose tree ran green:
`PSD_RASTER_BACKEND=cpu pytest modules/compositor -q` → 180 passed. The WP-07 shell
merge (`8eb12a9`) added `unit_compositor_photoshop_ui_shell.py` and took that run to
206 passed; the rows below keep the commit they were actually re-run at.

The two visual claims no assertion can state outright — "a wipe rather than a flicker" and
"without jitter" — carry a quantitative proxy instead of a fake green check, defined below and
checked by hand against the checklist after that row.

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| Canvas Mapping round-trips representative scene and output points within tolerance | Automated | `tests/unit_compositor_canvas_mapping.py` | `test_native_scene_center_maps_to_document_center`, `test_clip_bounds_are_in_world_coordinates_without_dead_transform`, `test_runtime_document_rect_is_preserved_as_mapping_source_of_truth` | `fa19c37` |
| Interaction UI shows the cursor during `DRAG`, the brush ring during `BRUSH`, and hides both outside their action ranges | Automated | `tests/regression_compositor_interaction_overlay_coords.py`, `tests/regression_compositor_interaction_overlay_tracking.py` | visible: `test_drag_mid_frame_cursor_is_visible_on_canvas`, `test_brush_frame_ring_is_visible_on_canvas`; hidden outside range: `test_drag_cursor_no_spawn_and_wait_plateau`, `test_brush_ring_y_inside_document_hole_when_visible` | `fa19c37` |
| Photoshop UI renders proportional header, footer, sidebars, document viewport, and Layers panel at 1080×1920 | Proxy + Manual | `tests/regression_compositor_ui_canvas_scaling.py`, `tests/unit_compositor_photoshop_ui_safe_area.py`, `tests/unit_compositor_photoshop_ui_shell.py` | `test_rasterized_ui_shell_retains_header_and_layers_panel_within_viewport` proves every region is present and inside the frame; `test_photoshop_safe_areas_share_runtime_boundaries` proves the regions share one transform. `unit_compositor_photoshop_ui_shell.py::test_certified_shell_renders_without_exception`, `::test_certified_layout_matches_pre_refactor_geometry` and `::test_legacy_colour_names_keep_their_pre_refactor_values` pin the certified render, its pre-refactor geometry, and the palette tuples, so a later proportional change has to be deliberate. No test compares the rendered chrome against the design's proportions: Manual visual QA | `8eb12a9` |
| Design Mockup preserves manifest-declared order from Scripting, not a hardcoded fixture order | Automated | `tests/unit_compositor_design_mockup.py` | `test_mapper_preserves_manifest_order_and_native_centers` | `fa19c37` |
| The bottom-most PSD layer is treated as the base plane; upper layers follow in file order | Proxy | `tests/unit_compositor_frame_stream.py`, `tests/unit_compositor_design_mockup.py`, `modules/scripting/tests/acceptance_fr002_classify_layers.py` | The compositor never inspects PSD depth: it trusts the incoming order, asserted by `test_iter_frames_keeps_static_planes_in_every_frame` plus `test_mapper_preserves_manifest_order_and_native_centers`. The bottom-is-background ruling itself is Scripting's: `test_fr002_background_is_bottom_most_and_style_none` and `test_fr002_lone_layer_classifies_as_background_with_no_reveal` | `fa19c37` |
| Brush reveal is progressive and follows the selected object-oriented direction | Automated | `tests/unit_compositor_hardening.py`, `tests/regression_compositor_interaction_overlay_coords.py`, `modules/animator/tests/acceptance_fr002_brush_path.py` | `TestSoftEdgeBrushReveal::test_mid_progress_keeps_soft_gradient_frontier`, `TestSoftEdgeBrushReveal::test_zero_and_full_progress_bounds`, `test_brush_motion_delta_is_zero_reveal_in_place`, `test_fr002_sweep_follows_longest_axis` | `fa19c37` |
| Clipping starts after motion or reveal completion and appears as a wipe rather than a flicker | Proxy + Manual | `tests/unit_compositor_hardening.py`, `modules/scripting/tests/acceptance_fr003_sequential_timing.py`, `modules/animator/tests/unit_animator_timeline.py` | Proxy: the frontier is soft-edged and monotone at mid-progress (`TestSoftEdgeBrushReveal::test_mid_progress_keeps_soft_gradient_frontier`), the clip hold is scheduled only after the reveal window (`test_fr003_p0_durations_and_clip_hold_per_layer`), and a clip no shorter than the window keeps a positive window instead of collapsing (`test_clip_mask_longer_than_the_window_is_clamped_not_collapsed`). "Wipe rather than a flicker" as a pixel claim stays Manual visual QA | `fa19c37` |
| Camera translation and zoom affect UI and artwork together without jitter | Proxy + Manual | `tests/regression_compositor_ui_canvas_scaling.py`, `tests/unit_compositor_camera_projection.py`, `tests/regression_compositor_ui_screen_fixed.py` | Proxy: one camera state per frame drives every plane (`test_orchestrator_locks_ui_and_interaction_planes_to_camera`), UI scale equals the perspective projection exactly at 1:1 (`test_ui_scale_matches_perspective_projection_exact_1to1`), interpolation is continuous between keyframes and clamped outside them (`test_camera_motion_interpolates_pan_tilt_and_zoom`, `test_camera_motion_clamps_outside_keyframe_range`), and chrome stays screen-fixed under zoom and pan (`test_ui_chrome_quad_is_screen_fixed_across_zoom_and_pan`). Sub-pixel shimmer stays Manual visual QA | `fa19c37` |
| `iter_frames` yields `SceneFrame` objects with monotonically increasing indices and no GPU dependencies | Automated | `tests/unit_compositor_frame_stream.py`, `tests/contract_compositor_import_surface.py` | `test_iter_frames_yields_monotonic_scene_frames`, `test_iter_frames_is_lazy_and_memory_bounded`, `test_every_compositor_module_imports_without_runtime_errors` | `fa19c37` |
| One orchestrator run rejects a concurrent second video | Automated | `tests/unit_compositor_orchestrator.py` | `test_prepare_scene_reserves_and_releases_single_run`, `test_orchestrator_rejects_second_video_while_first_is_active` | `fa19c37` |

### Quantitative proxies owed by the two visual claims

Proxy definitions, so a later run can automate them rather than re-arguing that they cannot be:

- **Wipe, not flicker**: across consecutive frames inside one reveal, the alpha frontier of the
  design plane moves monotonically toward the mockup silhouette and no plane's coverage drops by
  more than one brush step between adjacent frames. The existing structural stand-in is
  `TestSoftEdgeBrushReveal::test_mid_progress_keeps_soft_gradient_frontier`, which asserts a
  gradient band rather than a hard edge at 50 % progress.
- **No jitter**: the projected output position and scale of every plane is a continuous function of
  frame index, with a bounded first difference, and UI chrome plus artwork share one
  `CameraState` per frame. `test_ui_scale_matches_perspective_projection_exact_1to1` and
  `test_orchestrator_locks_ui_and_interaction_planes_to_camera` assert the shared-transform half;
  the bounded first difference is not asserted anywhere.

### Manual visual QA checklist

Run one render per scenario and watch at 1×, then at 0.25×:

1. Photoshop chrome: header, footer, both sidebars, document viewport, and Layers panel keep the
   designed proportions at 1080×1920, and nothing overlaps the document hole.
2. Clipping: each design enters as an edge that travels across the mockup, never as an on/off
   strobe, and the travel starts only after that layer's motion or reveal ends.
3. Camera: pans and zooms move chrome and artwork as one rigid image with no shimmer, no
   per-plane lag, and no one-frame snap at a keyframe boundary.

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 206 functional tests across 16 committed files green at `8eb12a9`; benches (12 tests, 6 files) out of the gate since root `WS-07` (`7950553`). |
| Type gate | Done | `mypy --config-file mypy-compositor.ini modules/compositor/src` now runs in the `ci.yml` Lint job as of root `WS-03`/`WS-04` closure at `c418256`. |
| Scenario evidence | Done | All 10 FRD Test Scenarios carry named tests in [Scenario evidence](#scenario-evidence), re-run green at `fa19c37` and re-checked against the WP-07 shell suite at `8eb12a9`. 6 rows are Automated; the 4 Proxy rows say so, with their proxy definitions and a manual visual QA checklist written down rather than claimed as automated. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

| ID | FRD Ref | Item | Reason |
|---|---|---|---|
| COMP-02 | FR-002 | Ease the active-layer highlight instead of popping it (plan WP-07.13, V-5) | The merged shell at `8eb12a9` still switches the highlight in one frame. Easing its alpha changes every certified frame after a layer switch, so it needs a re-certification decision, not a refactor. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-14 | P0-48 merged as `cd0e397` (PR #48) after 433/433 on the merge branch | @raka |
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Benches taken out of the pass/fail gate (`7950553`) | @raka |
| 2026-09-15 | 180 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
| 2026-09-15 | COMP-01 closed: 10 scenarios mapped to named tests at `fa19c37`, with quantitative proxy definitions and a manual visual QA checklist for the claims no test states outright | @raka |
| 2026-09-15 | WP-07 shell merge landed at `8eb12a9`: certified 1080x1920 pixels byte-identical, gate at 206 tests, V-5 highlight easing deferred as `COMP-02`, three pre-existing shell defects recorded as `COMP-03`..`COMP-05` | @raka |
| 2026-09-16 | `X-A3` closed at `165a50f`: the debug scene-graph assembly left the CLI surface. New `CompositorDebugProtocol` contract and `CapabilitiesDebugInspection` capability own `SceneFrame` construction, software rasterization and the safe-area overlay; `CompositorContainer` wires it and `DebugCommand` consumes it. The three CLI subprocess tests now pin `PYTHONPATH` to their own checkout, because running the entry script without it let an editable install in a different tree answer `import modules.*`. CLI 90 green, compositor/renderer/api/system/animator/shared 543 green + 3 skipped, scan 0 findings | @raka |
| 2026-09-16 | Merged-plan fixes re-verified at branch tip `008bae7` and their rows closed: `COMP-04` at `79df868`, `COMP-05` at `cab4b9a`, `COMP-03` at `54648bb` — `PSD_RASTER_BACKEND=cpu pytest modules/` → 723 passed, 3 skipped; `ruff check modules/` clean; `lint-arwaky-cli scan .` reports 0 findings repo-wide, with no config exception and no suppression comment | @raka |
| 2026-09-16 | Merged-plan `X-T3` removed the dead clip path from this module: `CompositedSceneVO.clip_bounds` and `SceneFrame.clip_bounds` are deleted (both always `None`, read by no production code) and FR-005's `SceneFrame` output no longer promises design clip bounds. `CanvasMapping.clip_bounds_world()` stays — it is still asserted by `test_clip_bounds_are_in_world_coordinates_without_dead_transform` and specced in FR-004. Re-measured: 724 passed + 3 skipped, scan 0 findings | @raka |
| 2026-09-16 | Merged-plan `X-M1`/`X-M2` opened as `COMP-06` and measured: `569f10b` instance-scoped the parsed-PSD cache, `89b86ef` moved the reveal/silhouette caches onto their owning class with byte budgets, and a 300-frame CPU render plus a gc raster census showed the two slices are neutral on this fixture (1388.8 MiB peak RSS before and after) while pinning the remaining growth on `utility_texture_registry._texture_store` at 512 entries / 1293.8 MiB | @raka |
| 2026-09-16 | `COMP-07` opened (P0) from the `X-T5` live walkthrough: on one long-lived `psd-api` process only the first render can succeed — `_guard_idle_stage` compares the never-reset observability field `self._stage` against the active-stage set, so any run that ends on `VALIDATING`/`COMPOSITING`/`ENCODING` leaves the next `POST /api/renders` accepted with HTTP 200 and then failed with `Pipeline already running`, indefinitely. The concurrency promise itself is intact: `_acquire_run` still answers a genuinely busy pipeline with 409 `ACTIVE_JOB_CONFLICT`, which is why no suite catches this — they all build a fresh orchestrator | @raka |
| 2026-09-16 | `COMP-07` reproduced independently of the walkthrough that found it: three sequential `POST /api/renders` against one fresh `psd-api` process at `89b86ef` gave `completed` then `failed` twice with `VALIDATION_FAILED` / `Pipeline already running`, all three accepted with HTTP 200, so the row is confirmed as P0 rather than a walkthrough artifact. Fix not yet attempted — `agent_compositor_orchestrator.py` carries an uncommitted in-flight edit from the parallel Photoshop-UI split | @raka |
| 2026-09-16 | Merged-plan `X-M1` shell slice and `X-A4` Photoshop-UI split landed together: the 999-line `utility_photoshop_ui.py` is deleted, not barrelled, and split into `utility_photoshop_geometry` / `_assets` / `_chrome` / `_layers` — all four are AES leaves (taxonomy + stdlib + PIL only) because AES201 forbids a utility importing a utility, so the composing class is the capability and shared output-space geometry crosses as the frozen `PhotoshopShellLayout` carrier. The four shell caches became instance state on `CapabilitiesPhotoshopUI` with byte ceilings 24 MiB / 32 MiB / 128 MiB / 1 MiB (the icon fallback was an uncapped dict), cutting worst-case shell retention from ~1.7 GiB + unbounded to 185 MiB per instance. Dead `_compose_photoshop_ui_frame` / `_fit_document_into_viewport` and their now-orphaned `DOCUMENT_FILL_SCALE` are gone. Pixel parity re-verified independently against the pre-split monolith: 80 cases (5 output sizes × 0/1/4/7 layers × frames 0/50 × with and without a layer source) hash byte-identical, on top of the 808-frame harness run during the split; `pytest modules/compositor modules/shared` → 253 passed, `ruff check modules` clean, `lint-arwaky-cli scan .` 0 violations, mypy (shared+compositor, compositor, cli) clean, format baseline 116 → 115 files | @raka |
