# FRD — PSD Timelapse Compositor

## Feature Overview

```text
job pipeline → compositor aggregate entry
                 → compositor pipeline (run reservation, stage, progress, cancel)
                   → session drive (setup, import, timeline, keyframes)
                     → EffectCraft session (transport selection)
                       → MCP stdio transport (spawn, JSON-RPC 2.0 framing, deadline)
                     → drag keyframes
                     → brush keyframes
                     → brush mask reveal
                     → camera keyframes
                   → prepared scene description (.ecproj + manifest paths)
```

The **Compositor** feature sits between the upstream scripting and animator features and the EffectCraft engine, and turns one extracted PSD document into a saved `.ecproj` composition plus a run-static scene description consumed by the downstream render step.

## Functional Requirements

### FR-COMPOSITOR-001: Drive the EffectCraft preparation session

**Description:** The feature shall drive the full EffectCraft preparation pipeline for one run over an already-connected session: create the project and vertical composition, import the PSD layers and overlay assets, bind them into the main composition, apply per-layer timing, delegate drag, brush, and mask-reveal keyframe application to their capabilities, apply camera keyframes, enforce the 3D-layer whitelist, persist the project once, and close the session. Each phase shall be interruptible at a safe sequential boundary when the caller requests cancellation.

#### Business Logic

- The preparation phase shall create a new EffectCraft project and a 1080×1920 (9:16 vertical) composition named `PSD Timelapse <psd-stem>`, using the frame rate and total duration from the scripting manifest; the composition shall use 16 motion-blur samples, the `advanced3D` renderer, and motion blur enabled, and shall be opened as the active composition before any layer operation.
- The PSD shall be imported with `file.import` using `importAs: compositionLayerSizes` and `addToComp: false`; the imported composition shall be opened, its layer names and image items enumerated, and the fit transform derived from the imported composition dimensions (falling back to the scripting manifest canvas, then 1080×1920) onto the 1080×1920 composition.
- Every imported image item shall be added to the main composition in reverse layer order so the top-most PSD layer lands on top; each added layer shall receive 3D transforms and motion blur, be renamed to the cleaned layer name, restore its anchor and position fitted into composition space, and receive any non-`Normal` blend mode declared in the scripting manifest.
- A layer mapping from manifest layer identifiers (and display names) to EffectCraft layer identifiers shall be built during binding and reused by the timing and keyframe phases.
- Per-layer timing shall set each layer's in-point to `visible_range[0] / fps` and its out-point to the composition duration so revealed layers remain visible until the composition ends; static layers without animator entries shall have in-point 0 and out-point equal to the total duration.
- The drag manifest shall be applied before the brush manifest, each through its own capability (FR-COMPOSITOR-006 for drag, FR-COMPOSITOR-007 for brush); the drag and brush keyframe times shall be clamped to each layer's active range `[in, out]`.
- Keyframe application shall enable animation on each property before the first key (`prop.toggleAnimation`, then `prop.addKey` per key at `frame / fps`).
- Keyframe interpolation shall default to linear and shall use ease-in-out when the manifest declares silk easing.
- Property mapping: opacity keys map to `opacity`; position keys map to `transform/position/X` and `transform/position/Y`; rotation keys map to `transform/rotation`.
- The camera manifest shall be applied by the camera capability (FR-COMPOSITOR-002), then every name in the camera manifest's `three_d_layers` whitelist shall receive 3D and motion-blur switches via `layer.setSwitch`.
- The project shall be saved once at the end of preparation and the session shall be closed; a failure in any phase shall close the session before propagating the error.

#### Edge Cases

- An import that returns no composition identifier or no active-composition layer list shall return a validation error naming the missing EffectCraft response field.
- A manifest layer identifier that cannot be matched to an imported layer shall be skipped for timing and keyframes rather than failing the run.
- A `three_d_layers` entry that matches no layer shall be counted, and a warning naming every missing entry plus the resolved/total counts shall be logged instead of failing the run.
- Brush-reveal capsule shape names (`BrushReveal_{layer_id}`) shall be bound into the layer mapping after mask-reveal creation; if such a capsule name appears in `three_d_layers`, the switches shall be re-issued idempotently.
- Non-string entries in the `three_d_layers` array shall be dropped by the manifest reader before the whitelist is enforced.
- The temporary imported PSD composition shall be closed after import, before binding; a failed close shall log a warning and continue with the main composition active.
- A cancellation request observed between phases shall stop the run with a pipeline-cancelled error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Active EffectCraft session, PSD source path, composition frame rate and duration, manifest layers, camera/brush/drag manifest paths, `.ecproj` output path. Source: compositor pipeline. |
| **Output** | Persisted `.ecproj` at the work-dir project path; the connected session closed after save. Destination: work directory. |
| **Protocol** | `ICompositorEffectcraftSessionDriveProtocol` |
| **Method** | `drive_session_preparation` |
| **Event** | None |
| **Error** | `CompositorDomainError` — validation when an EffectCraft response lacks a required field (composition id, layer list, layer id), the delegated camera/mask-reveal error, the pipeline-cancelled error on cancellation, `Io` for session spawn/pipe I/O failures, or `Validation` for not-connected, engine, JSON, and timeout failures. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-001 | Manifests with fps 30 and total duration 10.2 s; preparation runs | `.ecproj` exists; the active composition is 1080×1920, 30 fps, with motion blur enabled and the `advanced3D` renderer. |
| FR-COMPOSITOR-001 | PSD with 5 visible layers; preparation runs | The main composition contains 5 bound layers in top-most-first order with cleaned names, threeD and motion blur enabled. |
| FR-COMPOSITOR-001 | Brush and drag layers in the manifests; preparation runs | Layer timings, drag keys, brush keys, and brush mask-reveal capsules exist, and any capsule named in `three_d_layers` receives the 3D and motion-blur switches idempotently. |
| FR-COMPOSITOR-001 | `three_d_layers` contains a numeric (non-string) entry; preparation runs | The numeric entry is dropped and the remaining string entries are processed without error. |
| FR-COMPOSITOR-001 | `three_d_layers` names an unknown layer; preparation runs | The run continues and a warning lists the unresolved entries with resolved/total counts. |
| FR-COMPOSITOR-001 | Import returns no composition identifier or no active-composition layer list; preparation runs | A validation error naming the missing response field is returned. |
| FR-COMPOSITOR-001 | A manifest layer identifier matches no imported layer; preparation runs | The layer is skipped for timing and keyframes and the run continues. |
| FR-COMPOSITOR-001 | Closing the temporary imported composition fails; preparation runs | A warning is logged and binding continues in the main composition. |
| FR-COMPOSITOR-001 | Cancellation requested before a phase starts; preparation runs | Preparation stops with a pipeline-cancelled error and the session is closed. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Setup success rate | 100% for valid manifests |
| Layer binding accuracy | 100% of imported layers bound to the manifest mapping |
| Whitelist application coverage | 100% of resolved 3D whitelist layers |

### FR-COMPOSITOR-002: Apply camera keyframes

**Description:** The feature shall create a 3D null object and a 3D camera in the active composition, link the camera to the null, and apply the camera manifest's position keyframes to the null. A missing, empty, or malformed camera manifest shall not fail the run.

#### Business Logic

- When the manifest has camera keyframes, the feature shall create a null layer named `Camera Null` (`layer.newNull`), a camera layer named `Main Camera` (`layer.newCamera`, 50mm preset), and link the camera to the null (`layer.setParent`); 3D transforms shall be enabled on both layers.
- The camera zoom shall be set to 3000 pixels, twice the 50mm preset value of 1500 pixels.
- The Main Camera's in-point shall be set to one frame before frame 0.
- Each `camera_keyframes` entry (key time `frame / fps`) bearing a `position` `{x, y, z}` shall add a key to the null's `transform/position` at the composition-centre coordinates plus the manifest offset, with the manifest `z` value unchanged, on the 1080×1920 composition; applied keys use linear interpolation.
- Camera zoom is set once; point of interest and orientation remain at the camera defaults.
- A missing camera manifest shall log a debug message, an empty `camera_keyframes` array shall be a silent no-op returning zero applied keyframes, and an unreadable or malformed camera manifest (broken JSON or missing `camera_keyframes` array) shall log a warning and apply no camera keyframes instead of failing the run.

#### Edge Cases

- A camera manifest entry without a `position` applies no keyframe.
- A `layer.newNull` or `layer.newCamera` response without a layer identifier shall return a validation error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Connected session, camera manifest path, frame rate. Source: preparation session drive. |
| **Output** | The session updated with the `Camera Null` layer, the `Main Camera` layer linked to the null, and the null's `transform/position` keyframes; the count of applied keyframes. Destination: active EffectCraft session. |
| **Protocol** | `ICompositorEffectcraftCameraProtocol` |
| **Method** | `apply_camera_keyframes_from_manifest_session` |
| **Event** | None |
| **Error** | `CompositorDomainError` — validation when a created camera/null layer returns no layer id; a session command failure is propagated; malformed manifests warn and skip. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-002 | A `position` entry at frame N; camera keyframes are applied | A `Camera Null` layer carries a `transform/position` key with the composition-centre coordinates plus the manifest offset at N/fps. |
| FR-COMPOSITOR-002 | An entry with no `position`; camera keyframes are applied | No keyframe is added for that entry. |
| FR-COMPOSITOR-002 | Malformed camera manifest (broken JSON or missing `camera_keyframes`); camera keyframes are applied | A warning is logged, zero keyframes are applied, and the run continues. |
| FR-COMPOSITOR-002 | Missing camera manifest; camera keyframes are applied | Zero keyframes are applied and the run continues. |
| FR-COMPOSITOR-002 | Empty `camera_keyframes` array; camera keyframes are applied | Zero keyframes are applied silently and the run continues. |
| FR-COMPOSITOR-002 | Valid manifest with a 50mm camera; camera keyframes are applied | The `Main Camera` is linked to the null, zoom is 3000 px, and its in-point is one frame before frame 0. |
| FR-COMPOSITOR-002 | `layer.newNull` or `layer.newCamera` returns no layer id; camera keyframes are applied | A validation error is returned. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Camera keyframe success rate | 100% for valid camera manifests |
| Camera keyframe duplication | 0 duplicated or skipped keys |

### FR-COMPOSITOR-003: Manage the EffectCraft session

**Description:** The feature shall own one persistent EffectCraft session per compositor run for connecting, executing engine commands, reading project information, saving the project, and closing the session. It shall also select the transport as specified below.

#### Business Logic

- The runtime transport shall be resolved from the prepare-scene request's optional transport override (set from the `--effectcraft-transport` flag), then the `EFFECTCRAFT_TRANSPORT` environment variable, then the default `mcp-stdio`; accepted values are `mcp-stdio` and `fake`.
- The `debug compositor` CLI shall reject an invalid `--effectcraft-transport` value with exit code 1 before scripting and animator run; an invalid `EFFECTCRAFT_TRANSPORT` value shall log a warning and fall back to `mcp-stdio`.
- The in-memory `fake` transport shall run the persistent preparation path with no spawned engine process and write its in-memory project state as JSON when saved.
- Connecting the session shall arm the selected transport: for `mcp-stdio`, the persistent engine child is spawned through the MCP stdio transport capability (FR-COMPOSITOR-008); for `fake`, the in-memory transport is armed; subsequent command execution, batch execution, project information, save, close, overlay import, and anchor restore operations shall operate on the connected session.
- Executing an engine command shall map one command id and its parameters to the engine's `command_run` tool; a batch shall send all steps in one atomic request; project information shall return the active composition and project state; saving shall persist the project to the supplied `.ecproj` path; closing shall terminate the child process and release transport resources.
- Importing an overlay shall import the shared asset as footage, add it to the composition, enable 3D switches, and rename it best-effort; the brush overlay shall additionally enable motion blur.
- A failing overlay rename shall log a warning and continue the import.
- Anchor restoration shall open the imported composition, read the layer's position and anchor, reopen the main composition, and write the fitted position, anchor, and (when the fit scale differs from 1) scale back to the main layer; unresolvable layer indices are skipped after reopening the main composition while command errors propagate.
- A save in persistent mode shall write the project once at the end of preparation (FR-COMPOSITOR-001).

#### Edge Cases

- Any command issued before the session is connected returns a not-connected error, mapped to a validation domain error.
- A timed-out MCP stdio request leaves the session disconnected so subsequent commands return not-connected errors (FR-COMPOSITOR-008).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Transport configuration (sources: prepare-scene request override from `--effectcraft-transport`, then `EFFECTCRAFT_TRANSPORT`, then the `mcp-stdio` default; accepted values: `mcp-stdio`, `fake`), engine command id and parameters, `.ecproj` path. Source: compositor pipeline. |
| **Output** | Command result value, batch result list, project info value, persisted `.ecproj`, or overlay layer id. Destination: compositor pipeline. |
| **Protocol** | `ICompositorEffectcraftSessionProtocol` |
| **Method** | `connect`, `exec`, `batch`, `info`, `save`, `close`, `restore_layer_anchor`, `import_brush_overlay`, `import_cursor_overlay` |
| **Event** | None |
| **Error** | `CompositorDomainError` — `Io` for spawn/pipe I/O failures, `Validation` for not-connected, engine, JSON, and timeout errors, and validation errors when an overlay import returns no item or layer id. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-003 | Fake session, `comp.new` then save | In-memory state is written as JSON to the target path. |
| FR-COMPOSITOR-003 | Default session; a command executes before connect | A not-connected validation error is returned. |
| FR-COMPOSITOR-003 | No transport override is supplied; session connects | The default `mcp-stdio` transport is used and the headless engine child is spawned. |
| FR-COMPOSITOR-003 | `EFFECTCRAFT_TRANSPORT` selects `fake` with no request override; preparation runs | The `fake` transport wins over the default and no engine process is spawned. |
| FR-COMPOSITOR-003 | `fake` transport selected via `--effectcraft-transport fake` or `EFFECTCRAFT_TRANSPORT=fake`; preparation runs | No engine process is spawned; the in-memory project is saved. |
| FR-COMPOSITOR-003 | Overlay assets imported during preparation | The cursor and brush overlays are imported as footage, added to the composition with 3D switches enabled and renamed; the brush overlay also has motion blur enabled. |
| FR-COMPOSITOR-003 | Overlay import rename fails | A warning is logged and the import continues. |
| FR-COMPOSITOR-003 | An invalid `--effectcraft-transport` value is passed to `debug compositor` | The command exits with code 1 before scripting and animator run. |
| FR-COMPOSITOR-003 | An invalid `EFFECTCRAFT_TRANSPORT` value is set | A warning is logged and the transport falls back to `mcp-stdio`. |
| FR-COMPOSITOR-003 | Anchor restoration runs for a resolvable layer | The imported layer's position, anchor, and fitted scale are written back to the main layer and the main composition is active afterward. |
| FR-COMPOSITOR-003 | Anchor restoration runs for an unresolvable layer index | The layer is skipped and the main composition is reopened for the remaining layers. |
| FR-COMPOSITOR-003 | An engine command fails during anchor restoration | The command error is propagated as a validation error. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Save calls per prepared scene on persistent transports | 1 |
| Engine process spawns under the `fake` transport | 0 |

### FR-COMPOSITOR-004: Apply brush mask reveal

**Description:** The feature shall create a rounded-rectangle (capsule) shape layer for each brush-revealed PSD layer and attach it as an alpha track matte so the target layer reveals progressively along the brush stroke instead of popping in at its in-point.

#### Business Logic

- All coordinates shall be transformed from PSD canvas space into the 1080×1920 EffectCraft composition using the fit transform (`offset_x + x * fit_scale`, `offset_y + y * fit_scale`).
- The sweep axis (horizontal or vertical) and a non-zero cross-axis size shall be derived from the layer's bounds in the scripting manifest, with the motion-keyframe span as fallback.
- The matte shall use the brush's sweep envelope and the same active keyframe range as the overlay; its semicircular tip sits inside the brush ring ahead of its center, offset proportional to the brush diameter and limited by the available clearance at the far edge.
- The shape layer shall be created with `layer.newShape` (rounded, full white fill, no stroke), with animation enabled on its roundness, size, and position before the first key; the trailing edge stays fixed while the capsule grows along the sweep axis, with linear interpolation across the reveal keys; the corner radius is half the cross-axis size scaled by the configured roundedness percentage.
- The shape layer shall receive Gaussian Blur (`effect.apply` with `ec.blur.gaussian`) on that same layer before it is attached: `effect.apply` returns a `paths` array, and `prop.set` sets `<paths[0]>/blurriness` to the fixed value 40. The blur is never keyframed and is applied for every matte reveal.
- The shape layer shall be attached to the target layer with `layer.setTrackMatte` (`kind: "alpha"`) and shall have 3D and motion-blur switches enabled.
- A failed `prop.toggleAnimation` shall log a warning and continue with the key insertion.
- Both the project-path application and the session application shall produce the same mask reveal.

#### Edge Cases

- Empty motion keyframes returns a validation error.
- A roundedness above 100, non-finite values, or a frame rate of zero or less is rejected with a validation error naming the offending values.
- An empty or whitespace shape name, a non-finite or non-positive cross-axis size, and a fit transform with non-finite values or a non-positive fit scale are rejected with a validation error naming the offending values.
- A missing or non-numeric target layer identifier returns a validation error.
- An `effect.apply` response whose `paths` is missing, empty, non-string, or empty returns a validation error naming the condition; a blur setup failure stops `layer.setTrackMatte` from running.
- Any engine or session command failure is propagated immediately and is never swallowed; a CLI failure reports the failing subcommand, exit code, and stderr (with stdout as fallback).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `.ecproj` path or connected session, target layer id, motion keyframes, brush keyframes, reveal configuration (sweep axis, frame rate, shape name, roundedness, cross-axis size, fit transform). Source: preparation session drive. |
| **Output** | Created shape layer id. Destination: caller and active EffectCraft session. |
| **Protocol** | `ICompositorEffectcraftMaskRevealProtocol` |
| **Method** | `apply_mask_reveal`, `apply_mask_reveal_session` |
| **Event** | None |
| **Error** | `CompositorDomainError` — validation for invalid reveal geometry or target id, and any EffectCraft command failure. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-004 | Empty brush keyframes with motion keyframes present; mask reveal is applied | The capsule grows along the sweep axis with a non-zero cross-axis size and the fit transform applied. |
| FR-COMPOSITOR-004 | Empty motion keyframes; mask reveal is applied | A validation error naming the empty motion keyframes is returned. |
| FR-COMPOSITOR-004 | Zero or negative cross-axis size; mask reveal is applied | A validation error naming the offending cross-axis value is returned. |
| FR-COMPOSITOR-004 | `prop.toggleAnimation` fails on a shape layer during mask reveal | A warning is logged and key insertion proceeds for the remaining keys. |
| FR-COMPOSITOR-004 | Brush-revealed layers in a fixture PSD; preparation runs | Alpha track mattes are created for every brush-revealed layer. |
| FR-COMPOSITOR-004 | Roundedness above 100; mask reveal is applied | A validation error naming the roundedness value is returned. |
| FR-COMPOSITOR-004 | Missing or non-numeric target layer id; mask reveal is applied | A validation error is returned. |
| FR-COMPOSITOR-004 | Empty or whitespace shape name; mask reveal is applied | A validation error naming the shape name is returned. |
| FR-COMPOSITOR-004 | Non-positive fit scale; mask reveal is applied | A validation error naming the fit-transform value is returned. |
| FR-COMPOSITOR-004 | Frame rate of zero or less; mask reveal is applied | A validation error naming the frame rate is returned. |
| FR-COMPOSITOR-004 | Non-finite cross-axis or fit-transform value; mask reveal is applied | A validation error naming the offending value is returned. |
| FR-COMPOSITOR-004 | A brush mask reveal runs against both the project path and a connected session | Both paths produce the same capsule shape, keys, and alpha track matte. |
| FR-COMPOSITOR-004 | An engine command fails during mask reveal | The engine error is propagated immediately (never swallowed). |
| FR-COMPOSITOR-004 | A mask reveal is applied to a brush layer | `effect.apply` runs with `ec.blur.gaussian` on the shape layer and `prop.set` sets `<paths[0]>/blurriness` to 40 before `layer.setTrackMatte`. |
| FR-COMPOSITOR-004 | `effect.apply` fails during mask reveal | The error is propagated and no alpha track matte is installed. |
| FR-COMPOSITOR-004 | The `effect.apply` response carries no usable `paths` entry | A validation error naming the offending condition is returned and no matte is installed. |
| FR-COMPOSITOR-004 | A CLI invocation fails during mask reveal | The error names the failing subcommand, exit code, and stderr (or stdout when stderr is empty). |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Mask reveal creation success rate | 100% for valid brush-revealed layers |
| Mask matte timing accuracy | < 1 frame offset |

### FR-COMPOSITOR-005: Run the compositor pipeline

**Description:** The feature shall expose the compositor pipeline entry through which a caller prepares a scene from a PSD, observes the active state, stage, and progress, and cancels at the next safe sequential boundary. The entry shall return a prepared scene description pointing at the saved EffectCraft project.

#### Business Logic

- The entry shall accept a prepare-scene request carrying the PSD path, work directory, optional background, and optional EffectCraft transport override; a missing PSD path or work directory shall return a validation error.
- One compositor run reservation shall be held for the duration of a prepare-scene call; a second prepare-scene call while a run is active shall fail with a run-reservation error, and the reservation shall be released when the call returns.
- Preparation shall validate the PSD source: the path must exist, resolve to a file, and carry a `.psd` extension; the sidecar manifests (camera, brush, drag) shall be written flat into the work directory as `camera-manifest.json`, `brush-manifest.json`, and `drag-manifest.json` alongside the regenerated `scripting-manifest.json` (the full animator manifest stays in memory per FR-ANIMATOR-001/005 and is not persisted as a file), and the project saved as the `.ecproj` file in that directory.
- Preparation shall invoke the upstream scripting flow to build the scripting manifest and the animator flow to build the camera, brush, drag, and animator manifests; a failure in either upstream step shall fail the preparation.
- Frame rate and total frame count shall be read from the scripting manifest, defaulting to the canonical 30 fps composition frame rate and one frame when absent or invalid; total duration is total frames divided by frame rate.
- The pipeline shall resolve the session transport per FR-COMPOSITOR-003 and prepare over the resolved transport.
- Progress shall be reported for each stage (`Planning`, `Animating`, `Compositing`, `Cancelled`, returning to `Idle` after the run) with a current count, total count, and message; a registered progress callback shall receive every report, and the stage shall be readable at any time.
- A cancel request shall be honoured at the next safe sequential boundary between preparation phases; the run then reports the `Cancelled` stage and returns a pipeline-cancelled error.
- The prepared scene description shall contain the source path, work directory, project path, scripting manifest path, total frames, frame rate, output size 1080×1920, manifest layers, the canonical 1080×1920 composition canvas rect, and screen-space transform; the PSD canvas feeds only the fit transform; the scene shall be validated before being returned.
- The response shall carry the operation result, the prepared scene (for prepare-scene), the active flag (for the active query), and the current stage; the stage query, progress-callback registration, and cancel operations shall each return the current stage.
- The pipeline shall not invoke the EffectCraft render command; rendering is owned by the downstream render step.

#### Edge Cases

- Another run already holds the reservation → run-reservation error; no work is performed.
- The PSD path does not exist or is not a file → I/O error naming the path.
- The PSD extension is not `.psd` → validation error naming the extension.
- An upstream manifest build fails → preparation fails with the upstream error.
- The scripting manifest is unreadable or invalid JSON → I/O or validation error naming the manifest.
- The scene description fails validation → validation error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | PSD source path, work directory, optional background, optional EffectCraft transport override, optional progress callback. Source: job pipeline or compositor orchestrator. |
| **Output** | Prepared scene description (source path, work directory, `.ecproj` path, scripting manifest path, total frames, frame rate, output size, manifest layers, canonical 1080×1920 composition canvas rect, screen transform), active flag, or current stage. Destination: caller. |
| **Protocol** | `ICompositorProtocol` |
| **Method** | `prepare_scene`, `active`, `stage`, `set_progress_callback`, `cancel` |
| **Event** | `PipelineProgress` (stage, current, total, message) delivered to the registered progress callback; stage transitions `Idle` → `Planning` → `Animating` → `Compositing` → (`Cancelled`) → `Idle` |
| **Error** | `CompositorDomainError` — run-reservation error when a run is active, I/O error for a missing PSD or unreadable manifest, validation error for unsupported extension or invalid scene, pipeline-cancelled error on cancellation, or a delegated preparation error. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-005 | Valid PSD and manifests at 30 fps; preparation runs | A prepared scene description is returned with output size 1080×1920 and the canonical composition canvas rect, and the `.ecproj` and named manifest files exist in the work directory. |
| FR-COMPOSITOR-005 | A prepare-scene call while a run is active; preparation runs | A run-reservation error is returned. |
| FR-COMPOSITOR-005 | A prepare-scene request with no `psd_path`; preparation runs | A validation error is returned. |
| FR-COMPOSITOR-005 | A prepare-scene request with no work directory; preparation runs | A validation error is returned. |
| FR-COMPOSITOR-005 | A non-existent PSD target; preparation runs | An I/O error naming the path is returned. |
| FR-COMPOSITOR-005 | A PSD path pointing to a directory or other non-file; preparation runs | An I/O error naming the path is returned. |
| FR-COMPOSITOR-005 | The scripting manifest has missing or invalid fps and total frames; preparation runs | The prepared scene uses the canonical 30 fps composition frame rate and one frame. |
| FR-COMPOSITOR-005 | Non-PSD extension; preparation runs | A validation error naming the extension is returned. |
| FR-COMPOSITOR-005 | An upstream manifest build fails; preparation runs | Preparation fails with the upstream error. |
| FR-COMPOSITOR-005 | The scripting manifest is unreadable or invalid JSON; preparation runs | An I/O or validation error naming the manifest is returned. |
| FR-COMPOSITOR-005 | The prepared scene fails validation; preparation runs | A validation error is returned. |
| FR-COMPOSITOR-005 | Progress callback registered; preparation runs | Each stage report is delivered to the callback and the stage advances through Planning, Animating, and Compositing. |
| FR-COMPOSITOR-005 | Cancel requested during preparation; preparation runs | Preparation stops at the next phase boundary with a pipeline-cancelled error; the stage is `Cancelled`. |
| FR-COMPOSITOR-005 | A run is in progress; active state is queried | The pipeline reports active. |
| FR-COMPOSITOR-005 | A run has completed; active state is queried | The pipeline reports not active and stage `Idle`. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Pipeline determinism | 100% for equal inputs |
| Cancellation response | Within one preparation phase boundary |
| Reservation exclusivity | 100% — no concurrent second run |

### FR-COMPOSITOR-006: Apply drag keyframes

**Description:** The feature shall apply the animator drag manifest to the active EffectCraft session: animate each dragged layer's position into the 1080×1920 composition, import the shared cursor overlay once, and keyframe the cursor overlay's position and opacity across coalesced drag windows.

#### Business Logic

- A missing drag manifest path shall be a no-op that issues no session command.
- Every drag entry's layer identifier shall resolve in the layer mapping; an unresolved identifier shall fail with a validation error naming the identifier.
- Drag coordinates shall be transformed from PSD canvas space into the 1080×1920 composition with the fit transform (`offset_x + x * fit_scale`, `offset_y + y * fit_scale`) and z = 0.
- Each drag key time (`frame / fps`) shall be clamped into the dragged layer's active range `[in, out]`; the cursor overlay's position keys shall share the dragged layer's clamped times.
- When no drag entry carries keyframes, the call shall be a no-op that issues no session command and does not import the cursor overlay.
- The cursor overlay shall be imported once per call through the session cursor-overlay import and reused for every drag entry.
- Dragged layer and cursor position keys shall use linear interpolation.
- Cursor opacity shall span coalesced drag windows: opacity 0 one frame before the window start when the start is above frame 0, 100 at the window start, 100 at the window end when the end is after the start, and 0 one frame after the window end.
- Drag windows gap-separated by at most one frame shall be coalesced into one window.

#### Edge Cases

- Missing drag manifest path → no-op, no cursor import, no session command.
- No drag entry carries keyframes → no-op, no cursor import, no session command.
- Unknown layer identifier in the drag manifest → validation error naming the identifier; no cursor import.
- Malformed drag manifest JSON → validation error; no cursor import.
- Cursor overlay import fails or returns a non-numeric layer identifier → the error propagates.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Persistent EffectCraft session, layer mapping (manifest layer identifier to composition layer identifier), drag manifest path, frame rate, fit transform, layer active ranges. Source: preparation session drive. |
| **Output** | Position keys on each dragged layer and on the cursor overlay plus cursor opacity keys; the cursor overlay imported once. Destination: active EffectCraft session. |
| **Protocol** | `ICompositorEffectcraftDragApplyProtocol` |
| **Method** | `apply_drag_manifest` |
| **Event** | None |
| **Error** | `CompositorDomainError` — validation for an unknown layer identifier, a malformed drag manifest, or a cursor overlay import failure; session command errors propagate. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Drag manifest with two dragged layers | Drag keyframes are applied | The cursor overlay is imported once; each dragged layer receives its transformed position keys at clamped times; the cursor shares the same keys. |
| Drag manifest with no keyframes | Drag keyframes are applied | No cursor overlay is imported and no session command is issued. |
| Drag manifest path does not exist | Drag keyframes are applied | The call returns success and no session command is issued. |
| Drag manifest names an unknown layer identifier | Drag keyframes are applied | A validation error naming the identifier is returned and the cursor is not imported. |
| Drag manifest contains malformed JSON | Drag keyframes are applied | A validation error is returned and the cursor is not imported. |
| Two drag windows separated by a one-frame gap | Drag keyframes are applied | Cursor opacity keys form one coalesced window that ramps 0 → 100 → 100 → 0. |
| Cursor overlay import fails | Drag keyframes are applied | The import error propagates. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe mapping accuracy | 100% of drag keyframes placed at the clamped layer time |
| Cursor overlay imports per call | ≤ 1 |
| Keyframe time clamping | 100% of keys within the layer active range |

### FR-COMPOSITOR-007: Apply brush keyframes

**Description:** The feature shall apply the animator brush manifest to the shared brush overlay layer: clamp each layer's motion and brush keys into its active range, import the brush overlay once, and apply position, scale, and opacity keyframes with the brush hidden outside each stroke window.

#### Business Logic

- All brush coordinates shall be transformed from PSD canvas space into the 1080×1920 composition with the fit transform (`offset_x + x * fit_scale`, `offset_y + y * fit_scale`) and z = 0.
- Motion and brush keyframe frames shall be clamped into each layer's active range `[in, out]`; an absent active range leaves the keys unchanged.
- An empty layer list shall be a no-op that issues no session command.
- When the planned keyframe operations are empty (no motion or brush keyframes), a warning shall be logged and the brush overlay shall not be imported.
- The brush overlay shall be imported once per call through the session brush-overlay import only when at least one keyframe operation is planned.
- Brush overlay scale shall be constant for a layer, derived from the brush stroke diameter scaled by the fit scale, falling back to the layer's cross-axis size scaled to the brush ring ratio, then to a 200 × fit-scale default; scale keys shall sit at the layer's first and last keyframe and shall not follow per-key brush size.
- Brush overlay position keys shall come from the layer's motion keyframes and use linear interpolation.
- Brush overlay opacity shall come from motion-keyframe opacity (0–1 scaled to 0–100) when the layer has no brush keyframes, and from brush-keyframe opacity (0–1 scaled to 0–100) at each brush keyframe; opacity shall be 0 outside each layer's stroke window spanning its motion and brush keyframes.

#### Edge Cases

- Empty layer list → no-op, no session command, no overlay import.
- No motion or brush keyframes → warning logged, brush overlay not imported.
- Layer without an active range → keys applied without clamping.
- Any session command failure during keyframe application → the error propagates immediately.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Persistent EffectCraft session, parsed brush layer manifests (motion and brush keyframes, stroke diameter), frame rate, fit transform, per-layer cross-axis sizes, layer active ranges. Source: preparation session drive. |
| **Output** | The brush overlay imported once and keyframed with position, scale, and opacity keys. Destination: active EffectCraft session. |
| **Protocol** | `ICompositorEffectcraftBrushApplyProtocol` |
| **Method** | `apply_brush_manifest`, `clamp_brush_keyframes`, `apply_ranged_brush_manifest` |
| **Event** | None |
| **Error** | `CompositorDomainError` — validation for a malformed brush manifest; session command failures propagate. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Brush layer with motion and brush keyframes | Brush keyframes are applied | The brush overlay is imported once with transformed position keys, constant per-layer scale keys, and opacity keys from the brush keyframes. |
| Brush layer with motion keyframes only | Brush keyframes are applied | The brush overlay opacity follows the motion keyframe opacity values. |
| Brush layer keys outside its active range | Brush keyframes are applied | All brush and motion keys are clamped into the active range. |
| Empty brush layer list | Brush keyframes are applied | The call returns success and no session command is issued. |
| Brush layers with no keyframes | Brush keyframes are applied | A warning is logged and the brush overlay is not imported. |
| Session command fails during brush keyframe application | Brush keyframes are applied | The error propagates immediately. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Brush overlay imports per call | ≤ 1 |
| Keyframe time clamping | 100% of keys within the layer active range |
| Brush keyframe parity | 100% against the animator brush manifest |

### FR-COMPOSITOR-008: Frame the MCP stdio transport

**Description:** The feature shall own the persistent headless EffectCraft engine child process and the JSON-RPC 2.0 stdio framing used by the session: spawn the child, send one tool call per request under a read deadline, and reap the child on close.

#### Business Logic

- Spawning shall launch the headless EffectCraft engine child with piped stdin and stdout, discard stderr, arm the pipe handles, and reset the request correlation sequence.
- One tool call shall write a single JSON-RPC 2.0 `tools/call` request line for the given tool identifier and arguments, read response lines until the correlation identifier matches (ignoring non-matching lines), unwrap the tool payload, and return the parsed engine result; a JSON `null` payload shall be returned as a null value, not an error.
- A missing child stdin or stdout handle, a dead child (zero-byte read), a JSON-RPC error object, a response without a result, an unparseable response, or an unconnected transport shall fail.
- Each call shall enforce a 65-second read deadline (the engine server times out requests at 60 seconds); exceeding the deadline shall return a timeout validation error and leave the session disconnected so subsequent calls report not-connected.
- Closing shall kill and reap the child process and drop the pipe handles.
- Transport failures shall map to the compositor domain error: spawn and I/O failures become I/O errors, everything else becomes a validation error; a missing engine binary shall report the install hint.

#### Edge Cases

- A tool call before spawn → not-connected validation error.
- Spawn fails because the engine binary is missing → I/O error naming the install hint.
- Child stdout closes mid-call (zero-byte read) → validation error naming the dead process.
- A response line with a non-matching identifier (notification or stray line) → ignored and reading continues.
- The read deadline elapses → timeout validation error and the session is disconnected.
- Close on an already-closed transport → success with no error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Engine tool identifier and JSON arguments (call); spawn and close take no arguments. Source: EffectCraft session. |
| **Output** | Parsed engine result value for the tool call; the spawned child process for the transport lifetime. Destination: EffectCraft session. |
| **Protocol** | `ICompositorEffectcraftMcpTransportProtocol` |
| **Method** | `spawn`, `call`, `close` |
| **Event** | None |
| **Error** | `EffectcraftError` spawn/I/O failures mapped to `CompositorDomainError::Io`, and `Validation` for not-connected, process death, JSON-RPC error, parse failure, and timeout. |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A spawned engine child answers a tool call | The tool call is sent | The parsed engine payload is returned. |
| The engine responds with a JSON `null` payload | The tool call is sent | A null value is returned without error. |
| The engine does not answer within the 65-second deadline | The tool call is sent | A timeout validation error is returned, the session is disconnected, and the next call reports not-connected. |
| The engine binary is missing at spawn | The transport is spawned | An I/O error naming the install hint is returned. |
| No engine child is spawned | A tool call is sent | A not-connected validation error is returned. |
| A non-matching response line precedes the matching response | The tool call is sent | The non-matching line is ignored and the matching payload is returned. |
| A transport is closed twice | Close is called | Both closes succeed with no error. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Read deadline | 65 seconds from request write |
| Unresponsive engine handling | 100% surfaced as a timeout validation error |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `CompositorOrchestrator` |
| Aggregate | `CompositorAggregate` |
| Method | `execute` |
| Request | `CompositorRequestVO` (operation plus optional PSD path, work directory, background, transport override, progress callback) |
| Response | `CompositorResponseVO` (prepared scene, active flag, or current stage; the prepared scene references `cursor.png` and `brush.png` overlay assets where used) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Backlog | Implementation status and gaps | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
