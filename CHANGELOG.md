# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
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

## [1.14.0] - 2026-12-26

### Added

- New `psd-tui` interactive terminal surface for working with timelapse jobs (#709)
- Camera follow brush: the camera can now track the brush while it reveals a layer (#721, #725)
- Mask-reveal capsules now anchor to the design edge, with support for reverse sweeps (#724)
- Single-frame render option for job and debug commands (#728)
- `job render` auto-generates the `.ecproj` project file when it is missing (#704)

### Fixed

- Job progress now preserves the last known percentage when a render fails (#701)
- Job status output no longer carries a trailing annotation (DS-CLI-005, #691)
- Mask reveal pins to its corner and scales outward instead of sweeping misaligned (#692)
- Help text: `job render --format` now advertises `png-sequence` and columns are aligned (#697)
- Corrupt or empty PSDs are rejected at queue time instead of failing later at render (#700)
- `three_d_layers` entries in the camera manifest that match no imported layer are no longer
  skipped silently: the session drive counts every miss, logs a warning with the full missing
  list and the resolved/total counts (DF-001b guard in `capabilities_compositor_session_drive`,
  pinned by `session_drive_layer_mapping_resolves_every_three_d_layer_name` and
  `clean_imported_layer_name_passes_bare_layer_names_through_unchanged`), and binds the
  brush-reveal capsule shape names (`BrushReveal_{layer_id}`) into `layer_mapping` so the
  animator's authoritative `three_d_layers` list resolves end-to-end

### Changed

- The camera business logic moved out of the `utility_effectcraft_runner`
  utility layer back into its home: `CapabilitiesCompositorEffectcraftCamera`
  (`capabilities_compositor_camera`) implements the restored
  `ICompositorEffectcraftCameraProtocol` and owns the camera-manifest key
  mapping (`camera_position`/`camera_orientation`/`camera_pointofinterest`/
  `camera_zoom` → `transform/position`, `transform/orientation`,
  `transform/poi`, `cameraOptions/zoom`) per ARCHITECTURE.md — camera is
  business-domain logic and belongs in the capability, not a stateless
  utility. The capability is constructed and exposed by `CompositorContainer`
  and injected into the session-drive capability. Malformed camera
  manifests now warn and skip instead of failing the run; an out-of-range
  `camera_zoom` (outside the animator's `CAMERA_ZOOM_MIN`..=`CAMERA_ZOOM_MAX`
  clamp range) now logs a warning.
- `job render` invokes `effectcraft-cli` on a prepared `.ecproj`; the standalone compositor
  rasterizer surface was retired and the EffectCraft transport collapsed to `mcp-stdio` (default)
  and `fake` (tests) (#719)
- EffectCraft transport: `Subprocess` and `bridge-tcp` fallbacks removed; unrecognized values
  warn and fall back to `mcp-stdio`
- The CLI download step in CI now verifies the downloaded binary is a Linux ELF (#661)

## [1.13.0] - 2026-12-25

### Added

- `debug animator` no longer dumps `camera-manifest.json` to stdout (#684)

### Fixed

- Mask-reveal lands on footage and the 2000px brush overlay is normalized (#662)
- 3D camera target stays at scene origin, pan produces parallax; zoom capped so the
  tracked layer fits the frame (#664, #668, #672)
- Job subcommand structured results moved from stderr to stdout (#687)
- Job status output no longer carries a trailing annotation (DS-CLI-005) (#682)
- Camera falls back to JSON bounds when the layer image map is empty (#666)
