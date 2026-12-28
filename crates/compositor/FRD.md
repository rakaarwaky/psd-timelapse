# FRD — PSD Timelapse Compositor

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks enforced with `lint-arwaky-cli`.

## Feature Overview

`psd-compositor`reads the scripting, brush, drag, camera, manifests produced upstream and converts one extracted PSD document into an EffectCraft composition. It creates a vertical 1080×1920 composition, imports the PSD  with layer-size mapping, shifts layers on the timeline, applies all keyframes from the animator manifest (opacity, position, rotation, scale), imports reusable cursor and brush overlay assets, applies their keyframes, and creates a 3D camera with zoom and follow-track keyframes. Every step runs through the EffectCraft CLI commands and saves into a single `.ecproj` that `effectcraft-cli render` consumes.

## Functional Requirements

### FR-COMPOSITOR-EC-001: Setup 

**Description:** Creates a new EffectCraft project (`.ecproj`) and a vertical 1080×1920 composition with the frame rate, total duration, and work area from the manifests.

#### Business Logic

- Creates or opens a `.ecproj` at the path supplied by the run planner.
- Creates a composition named `PSD Timelapse <psd-stem>` at 1080×1920 (9:16 vertical).
- Reads `fps`, `total_frames`, and `total_duration` from the scripting and animator manifests.
- Sets motion blur quality to Best and enables 3D transforms on the composition.
- Makes the composition active before any layer import or keyframe operation.

#### Edge Cases

- A missing output directory is created.
- An existing `.ecproj` at the target path is opened and its previous composition replaced.
- `fps` of 0 or a negative total duration returns a domain error naming the manifest value.

#### Technical Specification


| Aspect               | Detail                                                                                  |
| -------------------- | --------------------------------------------------------------------------------------- |
| Protocol             | `ICompositorSetupProtocol`                                                              |
| Method               | `create_effectcraft_comp`                                                               |
| Input                | `.ecproj` path, frame rate, total duration (seconds), source PSD path.                  |
| Output               | `.ecproj` path on disk; the active composition is recovered by later capabilities.      |
| EffectCraft Commands | `file.newProject`, `comp.new`, `comp.settings`, `comp.open`                             |
| Error                | `CompositorDomainError` naming the validation failure or the EffectCraft CLI exit code. |
| Event                | None                                                                                    |


#### Test


| Context                                         | When Action                    | Then Observable Result                                      |
| ----------------------------------------------- | ------------------------------ | ----------------------------------------------------------- |
| Manifest with fps 30 and total\_duration 10.2 s | `create_effectcraft_comp` runs | `.ecproj` exists; active comp is 1080×1920, 30 fps, 10.2 s. |
| Output directory missing                        | `create_effectcraft_comp` runs | Directory is created and `.ecproj` is written.              |
| fps is 0                                        | `create_effectcraft_comp` runs | Domain error; no file is written.                           |


#### Metric


| Target Metric                | Value |
| ---------------------------- | ----- |
| Setup Success Rate           | 100%  |
| CLI Invocation Latency (p95) | < 5 s |


---

### FR-COMPOSITOR-EC-002: Importer 

**Description:** Wraps the EffectCraft `file.import` command to bring a PSD, video, still image, cursor overlay, or brush overlay into the active composition as layers with auto layer sizes, then enables 3D transforms and motion blur on every imported layer.

#### Business Logic

- Accepts any media type supported by EffectCraft's importer: PSD, video, PNG, JPEG, TIFF, EXR, TGA, GIF, WAV, AIFF.
- Uses `importAs: compositionLayerSizes` so each PSD layer becomes a composition layer and preserves layer order, blend mode, and opacity.
- Enables 3D transforms and motion blur on all imported layers.
- Reusable cursor and brush overlays are imported once as footage and remain available across keyframes.
- Produces a `HashMap<manifest layer ID, EffectCraft item ID>` for downstream capabilities.

#### Edge Cases

- An unsupported file returns a domain error carrying the EffectCraft CLI message.
- An import with 0 layers returns an error noting the PSD has no visible content layers.
- `addToComp: true` is used when a comp is active; `newComp: true` is used otherwise.

#### Technical Specification


| Aspect               | Detail                                                                      |
| -------------------- | --------------------------------------------------------------------------- |
| Protocol             | `ICompositorEffectcraftImporterProtocol`                                    |
| Method               | `import_media`                                                              |
| Input                | Media file path, import mode (PSD layers or footage), optional `addToComp`. |
| Output               | EffectCraft item IDs and the layer-ID mapping.                              |
| EffectCraft Commands | `file.import`                                                               |
| Error                | `CompositorDomainError` naming the import failure.                          |
| Event                | None                                                                        |


#### Test


| Context                        | When Action         | Then Observable Result                                |
| ------------------------------ | ------------------- | ----------------------------------------------------- |
| PSD with 5 visible layers      | `import_media` runs | 5 items returned; mapping has 5 entries.              |
| Unsupported extension          | `import_media` runs | Domain error with the EffectCraft message.            |
| Cursor PNG imported as footage | `import_media` runs | One footage item returned, reusable across keyframes. |


#### Metric


| Target Metric                 | Value               |
| ----------------------------- | ------------------- |
| PSD Layer Import Success Rate | 100% for valid PSDs |
| Import Latency (p95)          | < 10 s              |


---

### FR-COMPOSITOR-EC-003: Timeline 

**Description:** Shifts layers on the EffectCraft timeline so each layer appears at the frame its animation begins and stays visible until the composition ends (or the manifest says otherwise).

#### Business Logic

- For each animated layer, sets `in` to `action.start_time` and `out` to `action.start_time + action.duration + action.clip_duration`, or `total_duration` when the layer stays visible.
- Static layers (reveal style `None`) get `in: 0`, `out: total_duration`.
- Brush-reveal layers start at the brush start frame.
- Drag-reveal layers start at the drag start frame.
- Preserves the layer order from the scripting manifest.
- Reusable cursor and brush overlays appear on their declared start frames and stay visible through the brush/drag action duration.

#### Edge Cases

- A start time past `total_duration` clamps to `total_duration` with a warning.
- A manifest layer ID missing from the import mapping returns a domain error naming the ID.

#### Technical Specification


| Aspect               | Detail                                                    |
| -------------------- | --------------------------------------------------------- |
| Protocol             | `ICompositorEffectcraftTimelineProtocol`                  |
| Method               | `apply_timeline`                                          |
| Input                | Layer mapping, animator manifest actions, total duration. |
| Output               | Updated `.ecproj` with all layer `in`/`out` times.        |
| EffectCraft Commands | `layer.setSwitch`, `comp.setSwitch`                       |
| Error                | `CompositorDomainError` naming the layer or timing issue. |
| Event                | None                                                      |


#### Test


| Context                                          | When Action           | Then Observable Result                                  |
| ------------------------------------------------ | --------------------- | ------------------------------------------------------- |
| Drag action starting at frame 30 (1 s at 30 fps) | `apply_timeline` runs | Layer `in` is 1.0 s; `out` is at least total\_duration. |
| Layer with no animator entry                     | `apply_timeline` runs | Layer `in: 0`, `out: total_duration`.                   |
| Manifest layer ID missing from mapping           | `apply_timeline` runs | Domain error naming the missing ID.                     |


#### Metric


| Target Metric                     | Value            |
| --------------------------------- | ---------------- |
| Timeline Application Success Rate | 100%             |
| Layer Timing Accuracy             | < 1 frame offset |


---

### FR-COMPOSITOR-EC-004: Keyframe 

**Description:** Applies all animator keyframes to the target EffectCraft layers: opacity, position X/Y, rotation, and scale keyframes, plus brush and drag keyframes.

#### Business Logic

- `prop.toggleAnimation` is called before the first key on each property.
- `prop.addKey` is called for each keyframe at `frame_index / fps`.
- Brush and drag layer keyframe times are clamped to the layer's active
  range `[in_sec, out_sec]` (the same values the `layer.timing` call
  uses). Cursor position keys share the dragged layer's clamped times. Cursor
  opacity uses the original drag windows. The Main Camera spans the full comp.
- Interpolation defaults to linear and uses ease-in-out when the manifest declares silk easing.
- Opacity keys go to `opacity`; position keys go to `transform/position/X` and `transform/position/Y`; rotation keys to `transform/rotation`.
- Brush keyframes map to opacity ramps (progress → opacity 0→100) on the brush overlay layer.
- Drag keyframes map to position keys from start to target on the drag layer.

#### Edge Cases

- Keyframe times past `total_duration` are clamped with a warning.
- A property that does not exist on a 2D layer enables 3D first, then adds the key.
- Layers without manifest keyframes stay static.

#### Technical Specification


| Aspect               | Detail                                                                   |
| -------------------- | ------------------------------------------------------------------------ |
| Protocol             | `ICompositorEffectcraftKeyframeProtocol`                                 |
| Method               | `apply_keyframes`                                                        |
| Input                | Layer mapping, animator keyframe list, fps, total duration.              |
| Output               | Updated `.ecproj` with all keyframes applied.                            |
| EffectCraft Commands | `prop.toggleAnimation`, `prop.addKey`, `keys.move`, `keys.interpolation` |
| Error                | `CompositorDomainError` naming the keyframe that failed.                 |
| Event                | None                                                                     |


#### Test


| Context                                           | When Action            | Then Observable Result                                 |
| ------------------------------------------------- | ---------------------- | ------------------------------------------------------ |
| Opacity keys at frames 10 (0.33 s) and 30 (1.0 s) | `apply_keyframes` runs | Two opacity keys exist at those times.                 |
| X position 0→100 px over 30 frames                | `apply_keyframes` runs | Two X keys at 0 s and 1.0 s with linear interpolation. |
| Brush progress 0.0→1.0 over 20 frames             | `apply_keyframes` runs | Opacity ramps 0→100 across the window.                 |
| Rotation key on a 2D layer                        | `apply_keyframes` runs | 3D is enabled and the rotation key is applied.         |


#### Metric


| Target Metric                     | Value            |
| --------------------------------- | ---------------- |
| Keyframe Application Success Rate | 100%             |
| Keyframe Time Accuracy            | < 1 frame offset |


---

### FR-COMPOSITOR-EC-005: Camera 

**Description:** Creates a 3D null object and a 3D camera in the active composition, links the camera to the null via `layer.setParent`, and applies camera keyframes from the camera manifest over the persistent EffectCraft session, via the `ICompositorEffectcraftCameraProtocol` capability (`capabilities_compositor_camera`), constructed and exposed by the composition root: each `camera_keyframes` entry carries only `position` `{x,y,z}`, applied to the null's `transform/position`.

#### Business Logic

- Creates the null layer (`layer.newNull` with name `Camera Null`) and the `Main Camera` layer (`layer.newCamera` with the 50mm `preset` param) when the manifest has camera keyframes, then links the camera to the null with `layer.setParent`, and enables the `threeD` switch on both the null and the camera via the shared `utility_effectcraft_three_d_camera` switch-on logic (the only place a threeD switch may be set).
- Sets the camera zoom to 3000 pixels, twice the 50mm preset value of 1500 pixels, for a 2× close-up throughout the video.
- Sets the Main Camera's in-point one frame before frame 0 so motion-blur samples at the start use the same camera throughout the shutter interval.
- Maps each `camera_keyframes` entry (key times in seconds, `frame / fps`):
  - `position` `{x,y,z}` → `transform/position` `[COMP_CENTER_X+x, COMP_CENTER_Y+y, z]` (comp 1080×1920 center; z passes through as written in the manifest).
  - The manifest supplies position keys. Camera zoom is set once, and point of interest and orientation are left at the camera defaults.
- A malformed camera manifest (unreadable file, broken JSON, or missing `camera_keyframes` array) logs a warning and skips camera keyframes instead of failing the run.
- Creates no keyframes when the manifest is missing or has no `camera_keyframes`.

#### Edge Cases

- A missing or empty camera manifest is a no-op.
- A `three_d_layers` entry that matches no layer in the session-drive `layer_mapping` (DF-001b guard) is counted, and a `tracing::warn!` names every missing entry plus the resolved/total counts so the mismatch is visible instead of a silent no-op. Brush-reveal capsule shape names (`BrushReveal_{layer_id}`) are bound into the drive's `layer_mapping` after mask-reveal creation so the animator's authoritative list resolves end-to-end. Capsule shape layers already carry threeD + motionBlur switches from `apply_mask_reveal_session`; if their names appear in `three_d_layers`, the guard re-issues the same `layer.setSwitch` calls — idempotent on the engine, but the duplicated execs are intentional (the authoritative list is the source of truth, not a dedup filter). Non-string entries in the `three_d_layers` array are dropped silently by the manifest reader before the guard ever sees them; the guard's resolved/total counts therefore only reflect string-valued entries.

#### Technical Specification


| Aspect               | Detail                                                                  |
| -------------------- | ----------------------------------------------------------------------- |
| Capability           | `capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera` implementing `ICompositorEffectcraftCameraProtocol` (protocol seam; wired in `CompositorContainer`, injected into the session-drive capability). |
| Input                | Persistent session, camera-manifest.json path, fps.                    |
| Output               | Updated session with the `Camera Null` layer, the `Main Camera` layer (linked to the null), and the null's position keyframes. Returns the number of keyframes applied (one per entry carrying a `position`). |
| EffectCraft Commands | `layer.newNull`, `layer.newCamera`, `layer.timing`, `layer.setParent`, `layer.setSwitch` (threeD on null + camera), `prop.set`, `prop.addKey` |
| Error                | `CompositorDomainError::Validation` when `layer.newNull`/`layer.newCamera` returns no layer id; malformed manifests warn and skip instead of failing. |
| Event                | `tracing::warn!` on malformed manifest.            |


#### Test


| Context                                | When Action         | Then Observable Result                                   |
| -------------------------------------- | ------------------- | -------------------------------------------------------- |
| A `position` entry at frame N         | `apply_camera_keyframes_from_manifest_session` runs | A null layer (`Camera Null`) gets a `transform/position` key carrying `[COMP_CENTER_X+x, COMP_CENTER_Y+y, z]` at N/fps. |
| A legacy entry (no `position`)        | `apply_camera_keyframes_from_manifest_session` runs | No keyframe is added for that entry.  |
| Malformed camera manifest (broken JSON, missing `camera_keyframes`) | `apply_camera_keyframes_from_manifest_session` runs | A warning is logged and camera keyframes are skipped; the run continues. |


#### Metric


| Target Metric                | Value                                |
| ---------------------------- | ------------------------------------ |
| Camera Keyframe Success Rate | 100%                                 |
| Camera Motion Smoothness     | 100% (no duplicated or skipped keys) |


### FR-COMPOSITOR-EC-006: EffectCraft Session 

**Description:** Owns a persistent EffectCraft transport session for one compositor run so setup/import/timeline/keyframe/camera steps execute over a connected session and the project is saved once at the end.

#### Business Logic

- Resolves the runtime transport from `EFFECTCRAFT_TRANSPORT` (`subprocess` | `mcp-stdio` | `bridge-tcp` | `fake`); default is `mcp-stdio` (`McpStdio`, persistent headless JSON-RPC 2.0 over stdio; plan `d77e51ff` PR8). `fake` (test-only, plan `d77e51ff` PR6/PR7) resolves to `EffectcraftTransportConfig::Fake`, which routes the persistent drive path through the in-memory `EffectcraftSession::with_fake_transport()` — no `effectcraft-cli` spawn.
- **Transport precedence (PR8):** CLI flag `--effectcraft-transport` > `EFFECTCRAFT_TRANSPORT` env var > default (`McpStdio`). The `effectcraft_mcp` Cargo feature flag has been removed; `EffectcraftSession::resolve_transport_override` / `resolve_transport_cli` is the single source of truth, and `resolve_transport()` delegates to `resolve_transport_override(None)`. Invalid `--effectcraft-transport` values on `debug compositor` fail immediately with exit code `1` before scripting/animator run, whereas an invalid `EFFECTCRAFT_TRANSPORT` env var logs a `tracing::warn!` and falls back to `McpStdio`. CI runs the single standard `cargo test --workspace`.
- `Subprocess` (per-capability `effectcraft-cli` invocations): used only on explicit selection (`--effectcraft-transport subprocess` or `EFFECTCRAFT_TRANSPORT=subprocess`) or automatic fallback when persistent `connect`/spawn fails.
- `McpStdio` / `BridgeTcp` (persistent): the runner connects the session, drives setup/import/timeline/keyframes/camera via `exec`/`batch`/`info`, calls `save(ecproj_path)` once, then `close()`. When `connect` fails (e.g. `effectcraft-cli` spawn error), `execute_preparation` logs a `tracing::warn!` and falls back to `Subprocess`.
- `BridgeTcp` reads the bridge address from `EFFECTCRAFT_BRIDGE_ADDR` and the token from `EFFECTCRAFT_CONTROL_TOKEN` (or the token file), falling back to `McpStdio` when connect/handshake fails.

#### Edge Cases

- `exec`/`batch`/`info`/`save` before `connect` return `NotConnected` (mapped to a domain validation error).
- Persistent transport connect failure logs a `tracing::warn!` and falls back to `Subprocess`; explicit `Subprocess` path never opens a session.
- `save` in persistent mode writes once at the end of `prepare_scene`.

#### Technical Specification


| Aspect    | Detail                                                                                       |
| --------- | -------------------------------------------------------------------------------------------- |
| Protocol  | `ICompositorEffectcraftSessionProtocol`                                                      |
| Method    | `connect`, `exec`, `batch`, `info`, `save`, `close`                                          |
| Input     | `EffectcraftTransportConfig`, optional bridge addr/token, command id + params, `.ecproj` path |
| Output    | command result `Value`, project-info `Value`, or persisted `.ecproj`                         |
| Error     | `CompositorDomainError` (mapped from `EffectcraftError`)                                     |
| Event     | None                                                                                         |


#### Test


| Context                                   | When Action                               | Then Observable Result                                              |
| ----------------------------------------- | ----------------------------------------- | ------------------------------------------------------------------- |
| Fake session, `comp.new` then `save`      | `exec`/`save` on `with_fake_transport()` | In-memory state is written as JSON to the target path.              |
| Default session, `exec` before `connect`  | `exec`                                    | `NotConnected` domain error.                                        |
| `Subprocess` transport (explicit/fallback)| runner `prepare_scene`                    | Per-capability protocols run; no session connect.                   |


#### Metric


| Target Metric                 | Value                                        |
| ----------------------------- | -------------------------------------------- |
| Persistent session save count | 1 per `prepare_scene` (persistent transports) |


### FR-COMPOSITOR-EC-009: BridgeTcp Transport

**Description:** Selects an EffectCraft control service via TCP with HMAC-SHA256 challenge handshake. When the bridge is unreachable, the session falls back to MCP stdio with a `tracing::warn!` log line.

#### Business Logic

- Accepts an optional `host:port` address; if absent or connection fails, the transport silently downgrades to `McpStdio` and logs a warning.
- Token resolution precedence (highest to lowest): explicit caller token → `EFFECTCRAFT_CONTROL_TOKEN` env var → `~/.config/effectcraft/control/<port>.token` file (port parsed from the address).
- On auth failure or connection refused, the warning message includes which token source was attempted last, so the user knows what to check.

#### Edge Cases

- Missing or empty address triggers immediate `McpStdio` fallback.
- IPv6 bracketed addresses (`[::1]:PORT`) are not parsed; use plain `host:port` only.
- When the bridge falls back to `McpStdio`, `connect_bridge` invokes `connect_mcp_stdio()` so subsequent `exec`/`info`/`save` calls run over the connected MCP stdio child (or, if `effectcraft-cli` cannot be spawned, `connect` returns an error and the runner falls back to `Subprocess`).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftSessionProtocol` |
| Method | `connect` (transport = `BridgeTcp`) |
| Input | optional `host:port` string, optional caller-supplied token |
| Output | `Result<(), CompositorDomainError>` — on bridge failure, returns `Ok(())` after downgrade |
| EffectCraft Commands | none (transport-initialisation only) |
| Error | `CompositorDomainError` (mapped from `EffectcraftError::Bridge` / `Json` / `Timeout`) |
| Event | `tracing::warn!` on downgrade |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|-----------------------|
| Bridge available, valid token | `connect(BridgeTcp, "127.0.0.1:9877", some_token)` | Session transitions to `BridgeTcp` mode; subsequent commands use the TCP pipe. |
| Bridge unavailable (connection refused) | `connect(BridgeTcp, "127.0.0.1:9877", some_token)` | Session falls back to `McpStdio`; `tracing::warn!` emitted; `exec/info/save` continue via MCP path. |
| No address given | `connect(BridgeTcp, None, None)` | Immediate `McpStdio` fallback; no warning beyond "BridgeTcp requires addr". |
| Invalid token (wrong HMAC) | `connect(BridgeTcp, "127.0.0.1:9877", wrong_token)` | Handshake returns `{"ok":false}`; session falls back to `McpStdio`; warning logs the handshake failure. |

---

### FR-COMPOSITOR-EC-010: Brush Mask Reveal

**Description:** Creates a rounded-rectangle (capsule) shape layer for each brush-revealed PSD layer and attaches it as an alpha track matte (`layer.setTrackMatte`) so the target layer reveals progressively along the brush stroke instead of popping in on its `in` frame.

#### Business Logic

- Runs on both the `Subprocess` path (`ICompositorEffectcraftMaskRevealProtocol::apply_mask_reveal`) and the persistent `McpStdio`/`BridgeTcp`/`Fake` session path (`ICompositorEffectcraftMaskRevealProtocol::apply_mask_reveal_session`).
- Transforms all coordinates from PSD canvas space into the 1080×1920 EffectCraft composition using `fit_transform` (`offset_x + x * fit_scale`, `offset_y + y * fit_scale`).
- Derives `sweep_axis` (`Horizontal` or `Vertical`) and non-zero `cross_axis_size` from the layer's bounds in `scripting-manifest.json` (or `motion_keyframes` span fallback).
- The capsule's sweep extent is always derived from `motion_keyframes` (running `[min .. max]` envelope along the sweep axis, so backtracking strokes never re-hide pixels). When `brush_keyframes` is present, `bk.size * fit_scale` (falling back to `cross_axis_size` when `<= 0.0`) modulates the cross-axis thickness per keyframe; when absent (the default upstream `brush-manifest.json` output), `cross_axis_size` is used unchanged.
- Keyframes `contents/group/contents/rect/roundness`, `contents/group/contents/rect/size` (`[width, height]`), and `transform/position` (envelope midpoint) so the capsule grows from `start` to `current`.
- Attaches the shape layer to the target layer via `layer.setTrackMatte` (`kind: "alpha"`).

#### Edge Cases

- Empty `motion_keyframes` returns a `CompositorDomainError::Validation`.
- `RoundedRectRevealConfig::validate` rejects `roundedness > 100`, non-finite or `fps <= 0.0`, empty / whitespace `shape_name`, non-finite or `cross_axis_size <= 0.0`, and `fit_transform` with non-finite values or `scale <= 0.0` (each error names the offending value(s)).
- A missing or non-numeric target `layer_id` returns a `CompositorDomainError::Validation`.
- Every `effectcraft-cli` / session command error is propagated immediately (never swallowed); CLI failures report the failing subcommand, exit code, and stderr (stdout fallback).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftMaskRevealProtocol` |
| Method | `apply_mask_reveal`, `apply_mask_reveal_session` |
| Input | `.ecproj` path (or active session), target layer id, `motion_kfs`, `brush_kfs`, `RoundedRectRevealConfig` |
| Output | Created shape layer id (`u32`) |
| EffectCraft Commands | `layer.newShape`, `prop.toggleAnimation`, `prop.addKey`, `layer.setTrackMatte` |
| Error | `CompositorDomainError` on validation or EffectCraft command failure |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|-----------------------|
| `brush_keyframes` empty, `motion_keyframes` present | `build_mask_reveal_plan` / `apply_mask_reveal_session` runs | Plan succeeds; sweep grows along sweep axis with non-zero `cross_axis_size` and `fit_transform` applied. |
| `Subprocess` or `Fake` persistent `prepare_scene` on `fixture-simple.psd` | `prepare_scene` runs | Mask reveal shapes and `alpha` track mattes are created for every brush-revealed layer. |
| Empty `motion_keyframes` or `cross_axis_size <= 0` | `apply_mask_reveal` runs | `CompositorDomainError::Validation` returned. |

## Public Interface

`psd-compositor` exposes `CompositorContainer`, `CompositorOrchestrator` (`CompositorAggregate`), `CompositorCapability` (`ICompositorProtocol`), `CapabilitiesCompositorEffectcraftSetup`, `CapabilitiesCompositorEffectcraftImporter`, `CapabilitiesCompositorEffectcraftTimeline`, `CapabilitiesCompositorEffectcraftKeyframe`, `CapabilitiesCompositorEffectcraftMaskReveal`, `CapabilitiesCompositorEffectcraftCamera` (`ICompositorEffectcraftCameraProtocol`), `EffectcraftSession` (`ICompositorEffectcraftSessionProtocol`, including the test-only `Fake` transport behind `with_fake_transport()`), plus the reusable overlay assets `cursor.png` and `brush.png`.

## Reference


| Artifact     | Purpose                                  | Link                                     |
| ------------ | ---------------------------------------- | ---------------------------------------- |
| PRD          | Business goals and scope                 | [PRD.md](../../PRD.md)                   |
| Backlog      | Implementation status and gaps           | [BACKLOG.md](BACKLOG.md)                 |
| Roadmap      | Timeline, phasing, and dependencies      | [ROADMAP.md](../../ROADMAP.md)           |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
