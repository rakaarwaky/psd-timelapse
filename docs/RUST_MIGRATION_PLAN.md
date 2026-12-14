# Full-Rust Migration Plan — psd-timelapse

> **rev 3** · 2026-12-12
> Scope: port all 9 Python modules under `modules/` to a Rust cargo workspace
> `crates/`, **one crate per Python module** (9 crates), conforming to
> `ARCHITECTURE.md` (AES 7-layer, Groups 1–7) at every step. PhotoCraft +
> FilmCraft are reference architectures (not layer templates). craft-libs
> is the shared dependency.
> Target: `cargo test` green on CI, `lint-arwaky-cli scan .` green,
> no Python on the hot pixel path, MP4 output byte-identical to the Python
> pipeline on the existing fixture corpus.

---

## 0. Revision History

- **rev 3 (2026-12-12)** — corrected against `ARCHITECTURE.md`:
  - Flattened per-crate layout: files directly under `crates/<member>/src/`,
    no `capabilities/`, `taxonomy/`, `utility/` subdirectories (AES703,
    AES705, AES702). Layer is a filename prefix, not a folder.
  - File naming: `layer_concern_role.rs` (AES101) with the
    AES102 Layer Suffix Policy enforced per layer.
  - `shared` holds only `contract_*` + `taxonomy_*` + `utility_*` +
    docs (`DATA.md`, `BACKLOG.md`) — no scene/math types moved here
    (AES701).
  - Import matrix respected (AES201): no utility→utility, no
    capability→capability, no surface→capabilities, agent depends on
    contract only.
  - Cycle `compositor ↔ renderer` broken within the feature rules
    (see §5), not by moving types to `shared`.
  - Each feature crate ships `FRD.md` + `BACKLOG.md` (AES702); surface
    crates (`cli`, `api`) ship `DESIGN.md` + `BACKLOG.md` (AES703);
    `shared` ships `DATA.md` + `BACKLOG.md` (AES701).
- **rev 2** — 9 crates, but folder-per-layer layout that violates AES703/AES705/AES702.
- **rev 1** — 16-crate layout; superseded.

---

## 1. Verdict

A full-Rust rewrite is feasible and AES-compliant. The two hardest pieces
have concrete, verified Rust equivalents:

- **PSD parsing** — `craft-psd` (MIT/Apache, clean-room, byte-exact
  round-trip, `#![forbid(unsafe_code)]`, 15 fuzz targets). Replaces
  `psd-tools` + the Python helpers
  (`capabilities_psdtools_adapter.py`,
  `utility_psd_loader.py`).
- **Video encode + MP4 mux** — `craft_media` (`isobmff::Mp4Writer`) +
  `craft_video` (feature-gated H.264/HEVC/ProRes/DNxHR/AV1 encoders).
  Replaces the `ffmpeg` subprocess in `utility_video_encoder.py`.

Everything else is a port of existing Python logic. Total new-code volume
is **~15 k LOC** across the 9 crates below.

---

## 2. Target Workspace Layout (9 crates) — ARCHITECTURE.md Vertical Slicing

`ARCHITECTURE.md` Group 7 mandates: **layers are filename prefixes, not
folders**. Each crate is flat under `crates/<member>/src/`:

```
crates/
├── shared/       # L0 · Shared member  (contract_* + taxonomy_* + utility_*  · DATA.md + BACKLOG.md)
├── scripting/    # L1 · Feature member (capabilities_* + agent_*_orchestrator · FRD.md + BACKLOG.md)
├── animator/     # L1 · Feature member
├── compositor/   # L2 · Feature member
├── render/       # L2 · Feature member
├── debug/        # L2 · Feature member
├── system/       # L2 · Feature member
├── cli/          # L3 · Surface member (surface_* · DESIGN.md + BACKLOG.md)
└── api/          # L3 · Surface member (surface_* · DESIGN.md + BACKLOG.md)
```

Cargo workspace `resolver = "3"`, edition 2024, MSRV 1.95 (matches
craft-libs).

### Crate Level Map (flat, per ARCHITECTURE.md Group 7)

| Level | Members | Depends on |
|---|---|---|
| 0 | `shared` | nothing (plus external leaf crates) |
| 1 | `scripting`, `animator` | L0 only (`shared`) |
| 2 | `compositor`, `render`, `debug`, `system` | L0 + L1 |
| 3 | `cli`, `api` | L0 + L1 + L2 (surfaces) |

Each member's level is the highest level among its production dependencies,
plus 0 if it has none. `root_*` composition files appear in L2/L3 members
and in `shared`; L1 rule members do not carry `root_*` files.

### Binary targets

- `crates/cli/src/root_cli_entry.rs` → binary `psd-timelapse`
- `crates/api/src/root_api_entry.rs` → binary `psd-api`

Binary targets are `[[bin]]` entries pointing at the `root_*_entry.rs`
file (AES102 `root` suffixes: `entry`, `container`).

### Per-crate flat file layout (example: `crates/scripting/`)

```
crates/scripting/
├── Cargo.toml
├── FRD.md                    # AES702  feature doc pair
├── BACKLOG.md                # AES702
├── src/
│   ├── agent_scripting_orchestrator.rs
│   ├── capabilities_scripting_runner.rs
│   ├── capabilities_psdtools_adapter.rs   # renamed: capabilities_craft_psd_adapter.rs
│   ├── capabilities_layer_classifier.rs
│   ├── capabilities_timeline_calculator.rs
│   ├── capabilities_scripting_manifest_writer.rs
│   ├── contract_scripting_protocol.rs
│   ├── contract_scripting_aggregate.rs
│   ├── taxonomy_scripting_vo.rs
│   ├── taxonomy_scripting_entity.rs
│   ├── taxonomy_scripting_constant.rs
│   ├── taxonomy_scripting_error.rs
│   ├── utility_scripting_geometry.rs
│   ├── utility_scripting_classification.rs
│   └── lib.rs
├── tests/
│   ├── contract_scripting_protocol.rs
│   ├── unit_craft_psd_adapter.rs
│   ├── integration_scripting_runner.rs
│   └── acceptance_manifest_schema.rs
└── benches/
    └── bench_psd_read.rs
```

The same flat pattern applies to the other 8 crates. **No subdirectories
under `src/`.** Test files follow AES103 Legal Test Prefixes
(`contract_`, `unit_`, `integration_`, `acceptance_`, `bench_` in
`benches/`).

---

## 3. Python → Rust Mapping (1:1) with AES Layer Roles

| Python module | Rust crate | Level | Member type | Layer files (AES102 suffix rules) |
|---|---|---|---|---|
| `modules/shared/` | `crates/shared` | 0 | Shared | `taxonomy_*_{vo,constant,error}.rs`, `contract_*_{protocol,aggregate}.rs`, `utility_common_*.rs` — **no** `capabilities_*`, `agent_*`, `surface_*` (AES701) |
| `modules/scripting/` | `crates/scripting` | 1 | Feature | `agent_scripting_orchestrator.rs`, `capabilities_*.rs`, `contract_scripting_{protocol,aggregate}.rs`, `taxonomy_scripting_{vo,entity,constant,error}.rs`, `utility_scripting_*.rs` |
| `modules/animator/` | `crates/animator` | 1 | Feature | `agent_animator_orchestrator.rs`, `capabilities_*.rs`, `contract_animator_{protocol,aggregate}.rs`, `taxonomy_animator_{vo,constant,error}.rs`, `utility_animator_*.rs` |
| `modules/compositor/` | `crates/compositor` | 2 | Feature | `agent_compositor_orchestrator.rs`, `capabilities_*.rs`, `contract_compositor_{protocol,aggregate}.rs`, `taxonomy_*_{vo,constant,error}.rs`, `utility_*.rs` |
| `modules/renderer/` | `crates/render` | 2 | Feature | `agent_renderer_orchestrator.rs`, `capabilities_*.rs`, `contract_renderer_{protocol,aggregate}.rs`, `taxonomy_renderer_{vo,constant,error}.rs`, `utility_*.rs` |
| `modules/debug/` | `crates/debug` | 2 | Feature | `agent_debug_orchestrator.rs`, `capabilities_*.rs`, `contract_debug_{protocol,aggregate}.rs`, `taxonomy_debug_{vo,error}.rs`, `utility_debug_visualizer.rs` |
| `modules/system/` | `crates/system` | 2 | Feature | `agent_system_orchestrator.rs`, `capabilities_system_*.rs`, `contract_system_{protocol,aggregate}.rs`, `taxonomy_system_{vo,constant,error}.rs`, `utility_orphan_cleanup.rs` |
| `modules/cli/` | `crates/cli` | 3 | Surface | `surface_cli_{command,interactive_command}.rs`, `taxonomy_cli_{vo,error}.rs`, `root_cli_{container,entry}.rs` |
| `modules/api/` | `crates/api` | 3 | Surface | `surface_api_*.rs` (controllers, views), `root_api_{container,entry}.rs`, `taxonomy_system_*.rs`, `utility_common_*.rs` |

Plus `modules/root_cli_main_entry.py` → `crates/cli/src/root_cli_entry.rs`,
`modules/root_api_main_entry.py` → `crates/api/src/root_api_entry.rs`.

### AES102 Layer Suffix Policy (enforced per file)

| Layer | Suffix | Allowed | Forbidden |
|---|---|---|---|
| `root` | strict | `entry`, `container` | — |
| `taxonomy` | strict | `vo`, `entity`, `error`, `event`, `constant`, `request`, `response` | — |
| `contract` | strict | `protocol`, `aggregate` | — |
| `utility` | flexible | any | `vo`, `entity`, `error`, `event`, `constant`, `protocol`, `aggregate`, `request`, `response` |
| `capabilities` | flexible | any | `vo`, `entity`, `error`, `event`, `constant`, `constants`, `protocol`, `aggregate`, `utility`, `request`, `response` |
| `agent` | strict | `orchestrator` | — |
| `surface` | strict | `command`, `controller`, `page`, `view`, `component`, `router`, `layout`, `hook`, `store`, `action`, `screen` | — |

### AES201 Import Matrix (13 scopes) — the rules that shape the port

| # | Scope | Allowed | Mandatory | Forbidden (key) |
|---|---|---|---|---|
| 1–4 | `taxonomy/*` | `taxonomy` | (entity/error/event → taxonomy vo\|constant) | agent, surface, contract, utility, capabilities, root |
| 5 | `utility` | `taxonomy` | — | agent, surface, contract, capabilities, root, **utility** |
| 6 | `contract(protocol)` | taxonomy, contract | taxonomy | agent, surface, capabilities, contract(aggregate), root |
| 7 | `contract(aggregate)` | taxonomy, contract | taxonomy | agent, surface, capabilities, root |
| 8 | `capabilities` | taxonomy, contract, utility | taxonomy, contract(protocol) | surface, agent, capabilities, root |
| 9 | `agent(orchestrator)` | taxonomy, contract(aggregate), contract(protocol), utility | taxonomy, contract(aggregate) | surface, capabilities, root |
| 10 | `root` | taxonomy, contract, capabilities, agent, surface | — | — |
| 11–13 | `surface` | taxonomy, contract(aggregate), utility | — | agent, capabilities, contract(protocol), root (+ surface-internal) |

Consequences for the Rust port:

- **Utility files import taxonomy only** (AES201 #5). Utility files cannot
  import each other. Shared low-level mechanics live in
  `crates/shared/src/utility_*` and are imported by capabilities/agents.
  This is exactly the current Python situation — `utility_software_rasterizer.py`
  importing renderer taxonomy is the anomaly to fix (see §5).
- **Capabilities never import other capabilities** (AES201 #8,
  cross-crate too). Cross-feature calls go through the other crate's
  `contract_*_aggregate`. The `root_*_container` in the consuming feature
  wires the concrete capability in.
- **Agents depend on contract only** (AES201 #9): `agent_*_orchestrator`
  injects a *protocol* (or aggregate), not a concrete capability. The
  composition happens in `root_*_container`.
- **Surfaces never import capabilities** (AES201 #11–13): `cli`/`api`
  surfaces call aggregates only.

### AES405 Agent Role — subsystem count

`check_agent_subsystem_count` (LOW) fires when an agent has **fewer than
2 injected protocol subsystems**. In Rust every `agent_*_orchestrator.rs`
must inject ≥2 protocols. Python already satisfies this (e.g.
`DebugOrchestrator` injects `IAnimatorProtocol` + `IScriptingProtocol`);
the Rust port must preserve it.

---

## 4. `shared` Crate — AES701 Purity

`crates/shared` holds **only**:

- `contract_*_{protocol,aggregate}.rs` — cross-feature public protocols
  (e.g. `IRasterizerProtocol`).
- `taxonomy_*_{vo,constant,error,entity}.rs` — VOs, constants, errors.
- `utility_*` — stateless functions, imported by features (AES504: must be
  imported by a capability/agent/surface/root, not only by other utility).
- `root_shared_container.rs` (if needed for wiring).
- `DATA.md` + `BACKLOG.md` (AES701 doc pair).

It must **not** hold `capabilities_*`, `agent_*`, or `surface_*` files
(AES701 `shared_has_forbidden_files`).

**Scene/math types stay in their feature crates** — they are feature
`taxonomy_*_vo` files, not shared types. The cycle break in §5 works
within the import matrix, not by moving types into `shared`.

---

## 5. Breaking the `compositor ↔ renderer` Cycle (without violating AES701)

The Python cycle: `compositor/utility_software_rasterizer.py` imports
renderer taxonomy (`layer_model_matrix`, `look_at`, `InteractionSpriteVO`,
warp math), while `renderer/capabilities_rasterizer_adapter.py` imports
`compositor/utility_software_rasterizer.py` + `SceneFrame`.

AES201 forbids this shape in Rust:

- `utility` may import **taxonomy only** — importing renderer taxonomy
  from compositor utility crosses the crate boundary illegally in spirit,
  and the cycle triggers AES205.
- Cross-feature capability→capability imports are forbidden (#8).

The clean fix, fully within the import matrix:

1. **`compositor` defines its own taxonomy**:
   `taxonomy_compositor_scene_vo.rs` (`SceneFrame`, `SceneLayer`,
   `CameraState`, `SceneTransform`), `taxonomy_compositor_blend_vo.rs`,
   `taxonomy_compositor_warp_vo.rs` (warp math), plus the model-matrix
   and `look_at` functions moved here as taxonomy.
2. **`render` depends on `compositor`'s contract**, not its utility:
   `compositor` exposes `IRasterizerProtocol` in
   `contract_compositor_protocol.rs`; `render`'s adapter implements it
   over the GPU rasterizer. `render` imports `compositor` taxonomy (VOs)
   only — that is allowed (#1–4 taxonomy→taxonomy, cross-crate via
   `contract` types).
3. **`compositor` does not import `render` at all.** The Python import
   `compositor → renderer` (taxonomy helpers) is replaced by compositor
   owning those helpers in its own taxonomy.

Dependency direction after the fix:

```
shared (L0) ──> scripting (L1) ──> animator (L1)
              └─> compositor (L2) ──> render (L2) ──> debug (L2)
                                     └─> system (L2) ──> cli (L3) / api (L3)
```

No back-edges. AES205 silent.

---

## 6. Migration Order (DAG, 9 phases, one PR per phase)

```
shared (L0) ──┬──> scripting (L1) ──> animator (L1)
              └──> compositor (L2) ──> render (L2) ──> debug (L2)
                                      └──> system (L2) ──> cli (L3), api (L3)
```

| Phase | Crate | Level | Depends on | Est. LOC | Doc pair | Effort |
|---|---|---|---|---|---|---|
| 1 | `shared` | 0 | — | 900 | `DATA.md` + `BACKLOG.md` | 3 d |
| 2 | `scripting` | 1 | shared | 1 200 | `FRD.md` + `BACKLOG.md` | 4 d |
| 3 | `animator` | 1 | shared, scripting | 1 000 | `FRD.md` + `BACKLOG.md` | 3 d |
| 4 | `compositor` | 2 | shared, scripting, animator | 2 500 | `FRD.md` + `BACKLOG.md` | 7 d |
| 5 | `render` | 2 | shared, compositor | 2 500 | `FRD.md` + `BACKLOG.md` | 8 d |
| 6 | `debug` | 2 | shared, scripting, animator, compositor, render | 500 | `FRD.md` + `BACKLOG.md` | 2 d |
| 7 | `system` | 2 | shared, compositor, render | 1 200 | `FRD.md` + `BACKLOG.md` | 4 d |
| 8 | `cli` | 3 | shared, scripting, animator, compositor, render, debug, system | 800 | `DESIGN.md` + `BACKLOG.md` | 3 d |
| 9 | `api` | 3 | shared, scripting, system | 1 000 | `DESIGN.md` + `BACKLOG.md` | 3 d |
| — | Integration + fixture parity | — | all | 1 500 | — | 5 d |

**Total: ~13.1 k LOC + 5 days of integration ≈ 41 working days.**
One engineer ~8–9 weeks; two engineers ~5 weeks.

---

## 7. Crate-by-Crate Notes (AES-aware)

### 7.1 `shared` (L0, port of `modules/shared`)
- `taxonomy_*`: `Uuid`, `FilePath`, `Duration`, `FrameCount`, `FrameRate`,
  `Rect2D`, `Bounds`, `BlendMode` (enum), `Opacity`, `PsdFilePathVO`,
  `ManifestPathVO`, `XDGPaths`, `PipelineStage`, `PipelineProgress`,
  `PsdToMp4Config`.
- `contract_*`: `IRasterizerProtocol` (shared by compositor + render).
- `utility_*`: filesystem provisioning, account store (ring/pbkdf2),
  FX-layer name check, request-id `tokio::task_local!`.
- No `capabilities_*`, `agent_*`, `surface_*` (AES701).
- `tracing` replaces `logging`; no import-time global-logger side-effect.

### 7.2 `scripting` (L1, port of `modules/scripting`)
- `capabilities_craft_psd_adapter.rs` (renamed from `capabilities_psdtools_adapter.py`):
  `craft_psd::PsdFile`, `layer_tree`, `iter_layers`, `layer.rgba8()`,
  `layer_f32(i, canvas)`, `user_mask(i)`, `composite_rgba8`, `icc_profile`,
  `exif`, `xmp`, `adjustment(i)`, `type_layer(i)`, `smart_object(i)`,
  `vector_mask(i)`, `animation_resource`, `timeline_descriptor`.
- `capabilities_layer_classifier.rs`: FX / brush / drag / adjustment /
  text / smart-object / group, over `LayerRecord` + `LayerNode`.
- `capabilities_timeline_calculator.rs`: maps `AnimationResource` +
  `TimelineInfo` into `craft_timeline::TimelineModel`.
- `capabilities_scripting_manifest_writer.rs`: JSON identical to the Python
  `ScriptingManifest` schema (parity-checked).
- `utility_scripting_geometry.rs`: byte-budget guard
  (`MAX_LAYER_RASTER_PIXELS`), bbox/alpha math (taxonomy imports only).
- L1 member: **no** `root_*_container.rs` yet (L1 rule members do not carry
  `root_*` files per Group 7). The composition root lives in `system`/
  `cli`/`api`. [See note in §9.]

### 7.3 `animator` (L1, port of `modules/animator`)
- `capabilities_brush_path.rs`, `capabilities_drag_path.rs`: pure math,
  no imports beyond taxonomy/contract/utility within the crate.
- `utility_animator_silk_easing.rs`: `silk_ease`, `natural_arc` — imported
  by `compositor` through its contract (utility files cannot import other
  utility files, AES201 #5, so compositor's `capabilities` calls the
  animator aggregate, not the utility directly).
- `utility_animator_bg_fade.rs`, `utility_animator_timeline.rs`,
  `utility_motion_quality.rs`.

### 7.4 `compositor` (L2, port of `modules/compositor`)
- `agent_compositor_orchestrator.rs` injects ≥2 protocols
  (`ICompositorProtocol` + `IAnimatorProtocol` — AES405 subsystem count).
- `capabilities_compositor_runner.rs`, `_scene_assembly.rs`,
  `_frame_composition.rs`, `capabilities_camera_projection.rs`,
  `capabilities_canvas_mapping.rs`, `capabilities_design_mockup.rs`,
  `capabilities_interaction_ui.rs`.
- `utility_software_rasterizer.rs` (CPU raster, `image` crate),
  `utility_texture_registry.rs` (LRU, `lru` crate),
  `utility_brush_reveal.rs` (masked reveal),
  `utility_psd_loader.rs` (layer raster extraction and silhouette
  discovery, currently used by `capabilities_compositor_scene_assembly`
  and `capabilities_design_mockup`).
- Own taxonomy for scene/math types (see §5):
  `taxonomy_compositor_scene_vo.rs`, `taxonomy_compositor_blend_vo.rs`,
  `taxonomy_compositor_warp_vo.rs`.
- `root_compositor_container.rs` wires scripting + animator aggregates in.

### 7.5 `render` (L2, port of `modules/renderer`)
- `agent_renderer_orchestrator.rs` injects ≥2 protocols
  (`IRendererProtocol` + `IFrameRasterizerProtocol`).
- `capabilities_frame_rasterizer.rs`, `capabilities_rasterizer_adapter.rs`
  (implements `IRasterizerProtocol` over the GPU path),
  `capabilities_render_context.rs` (backend selection via
  `craft_gpu_device`),
  `capabilities_surface_manager.rs`, `capabilities_video_encoder.rs`.
- GPU wgpu pipeline in `utility_gpu_rasterizer.rs`:
  `craft_gpu_wgpu::WgpuProvider` + `craft_gpu_providers::PremulCompositeProvider`
  + `MaskProvider`. WGSL shaders for 2.5D transforms, brush-reveal masks,
  camera-relative motion blur (FBO accumulation), blend-mode factors.
- YUV conversion (`craft_gpu_yuv::Converter`) and video encode
  (`craft_media::isobmff::Mp4Writer` + `craft_video` feature-gated
  encoders) live **inside** this crate as capability/utility files — no
  separate `gpu-yuv` / `video-encode` crates (rev 1 had them; rev 2/3
  fold them here per Raka's 9-crate diagram).
- `gpu-null` adapter for CI/headless; software fallback is the CI baseline.
- Progress + cancel via `tokio::select!` on a `CancellationToken`.

### 7.6 `debug` (L2, port of `modules/debug`)
- `agent_debug_orchestrator.rs` injects `IAnimatorProtocol` +
  `IScriptingProtocol` (AES405 — already satisfied by Python).
- Contact sheets (PNG via `image` crate), scene report (JSON),
  safe-area overlay, cursor/brush frame rendering.

### 7.7 `system` (L2, port of `modules/system`)
- `agent_system_orchestrator.rs` injects ≥2 protocols
  (`ISystemPipelineProtocol` + `ISystemProgressProtocol`, etc.).
- `capabilities_system_{pipeline,configuration,workspace,progress,evidence,logging}.rs`
  mirroring the Python seams.
- `root_system_container.rs` wires compositor + render aggregates in.
- XDG run dirs, JSON config, JSONL evidence, rotating log
  (`tracing-appender`), orphan cleanup.

### 7.8 `cli` (L3 surface, port of `modules/cli` + `root_cli_*`)
- `surface_cli_system_command.rs`, `surface_cli_scripting_command.rs`,
  `surface_cli_animator_command.rs`, `surface_cli_debug_command.rs`,
  `surface_cli_diagnostics_command.rs`,
  `surface_cli_interactive_command.rs` (smart surface, consumed by entry).
- `taxonomy_cli_vo.rs`, `taxonomy_cli_error.rs`.
- `root_cli_container.rs` + `root_cli_entry.rs` (`[[bin]] psd-timelapse`).
- `clap` v4; `ratatui` for interactive (optional, Python uses `rich`).
- Surface files never import capabilities (AES201 #11–13) — commands call
  aggregates through the container.

### 7.9 `api` (L3 surface, port of `modules/api` + `root_api_*`)
- `surface_api_controller.rs` (smart surface), `_run_controller.rs`,
  `_events_controller.rs` (SSE), `_inspect_controller.rs`,
  `_upload_controller.rs` (multipart), `_output_controller.rs`,
  `_auth_controller.rs`, `_request_controller.rs` (middleware),
  `surface_api_response_view.rs`, `surface_api_schema_view.rs`.
- `utility_common_auth.rs`, `utility_common_network.rs`,
  `utility_common_output_policy.rs` — note: AES703 forbids `utility_*` in
  a surface folder. Python `utility_common_*` files live in `api/` today;
  in Rust they move to `crates/shared/src/utility_*` (signature: they are
  shared mechanics, imported by the api surface through its container).
  This is the correct AES placement; Python's placement is the debt.
- `root_api_container.rs` + `root_api_entry.rs` (`[[bin]] psd-api`).
- `axum` + `tower` middleware; `utoipa` for OpenAPI; `jsonwebtoken` +
  `ring` for bearer/CSRF.

---

## 8. Reference Architectures (what we borrow — not layer templates)

### 8.1 PhotoCraft (`/home/raka/Project/photocraft`)
- **PSD ↔ document round-trip** via `io` crate.
- **CPU composition** via `compose` crate (model for `compositor`'s
  software rasterizer).
- **Vector rasterization** (`vector` crate), **text rendering**
  (`text` crate), **brush engine** (`engine-paint`/`paint` — model for
  brush-reveal in `compositor`).
- **Agent control** (`automation`, MCP over `engine-core`) — optional
  `api` feature.

### 8.2 FilmCraft (`/home/raka/Project/filmcraft`)
- **Exact-integer timebase** (`time` crate) — `animator`/`scripting`
  timeline math.
- **Keyframe model** (`project` crate: `Param`, `Keyframe`,
  `Interpolation`) — model for `animator`'s keyframe VOs.
- **CPU + GPU compositor pair** driven by one `FramePlan`, cross-tested —
  the model for the `compositor` (CPU) + `render` (GPU) split.
- **Export pipeline** (parallel render → encode → mux, progress/cancel,
  hardware-encoder registration) — template for `render`'s encoder.

### 8.3 craft-libs (`/home/raka/Project/craft-libs`)
Shared foundation (path-deps pinned to `rev`): `craft-psd`,
`craft-timeline`, `craft-ease`, `craft-gpu`, `craft-gpu-wgpu`,
`craft-gpu-null`, `craft-gpu-device`, `craft-gpu-yuv`,
`craft-gpu-providers`, `craft-cms`, `craft-color`,
`craft-color-transform`, `craft-frame`, `craft-media`, `craft-video`,
`craft-y4m`, `craft-mcp-server`, `craft-control`, `craft-image-codecs`,
`craft-jpeg`, `craft-png`, `craft-tiff`. License: MIT OR Apache-2.0.

---

## 9. Open AES Questions Resolved in This Plan

| Question | Answer |
|---|---|
| Does `scripting` (L1) carry `root_scripting_container.rs`? | Group 7: `root_*` files appear in L2/L3 members and `shared`; L1 rule members do not carry `root_*` files. **Python `modules/scripting/src/root_scripting_container.py` (the `ScriptingContainer` builder) is therefore an AES702 deviation today**, imported by `root_api_container.py`, `root_compositor_container.py`, and `root_debug_container.py`. In Rust, `scripting` exposes its aggregate through a plain `pub fn build_scripting_orchestrator()` in `capabilities_scripting_runner.rs`; the composition roots (`root_system_container.rs`, `root_cli_container.rs`, `root_api_container.rs`) wire it. |
| Where does `utility_psd_loader.py` (in compositor) go? | Ported to `crates/compositor/src/utility_psd_loader.rs`: it is used by `capabilities_compositor_scene_assembly` and `capabilities_design_mockup`, not by the scripting adapter. |
| Where do `api`'s `utility_common_*` files go? | `crates/shared/src/utility_common_*.rs` (AES703). Imported by the surface through the API container. |
| Does `animator`'s `silk_ease` utility get imported by compositor? | No direct utility→utility import (AES201 #5). Compositor's capability calls the `AnimatorAggregate` method that wraps `silk_ease`. |

---

## 10. Toolchain & CI (AES-aligned)

- **Rust**: 1.95+, edition 2024, `resolver = "3"`.
- **Lint**: `cargo clippy --all-targets --workspace -- -D warnings`,
  `cargo fmt --all`, **`lint-arwaky-cli scan .`** (the CI gate in
  `scripts/ci.sh` — must stay green throughout the migration).
- **AES-specific**: `#![forbid(unsafe_code)]` (AES304/318 forbids
  `unsafe`-adjacent bypasses; `unwrap`/`expect`/`panic!`/`todo!` never
  appear in production files).
- **Tests** (`cargo test --workspace`):
  - AES103 prefixes: `contract_*` (protocol impl exists), `unit_*`
    (one public function), `integration_*` (module + DI wiring),
    `acceptance_*` (business requirement), `bench_*` in `benches/`.
  - CPU vs GPU compositor parity (golden-image diff < 1/255 per pixel).
- **Parity gate**: `scripts/parity_check.py` (to be added as part of the
  migration) runs Python (`modules/`) and Rust (`crates/`) pipelines on
  the same fixtures; MP4 frame hashes must match. Python stays as a test
  harness until the last phase ships.
- **Perf gate**: `scripts/perf_gate.py` extended to the Rust `render`
  benchmark; p95 < 2 s/frame on 4-core CI (matches the Python target).
- **Doc gate** (AES601–610 + AES701/702/703/706): every crate ships its
  required doc pair from day one; `lint-arwaky-cli scan .` checks this.

---

## 11. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| `craft_video` H.264 quality < ffmpeg libx264 | Medium | Feature-flag: `rust-h264` (default) + `ffmpeg-h264` (fallback subprocess). Gate on PSNR > 38 dB on fixture corpus. |
| wgpu on headless CI (no GPU) | High | `gpu-null` for tests; `gpu-device` selects software adapter. GPU path runs only on GPU runners; CPU path is the CI baseline. |
| craft-libs crates still young (workspace 0.1.0) | Medium | Path-deps pinned to `rev` in `Cargo.toml`; vendor into the workspace if upstream moves fast. |
| Motion-blur parity (Python GPU vs Rust wgpu) | Medium | Cross-test CPU + GPU on identical frames; golden-image diff. |
| `SmartObject` resolution for linked (non-embedded) files | Low | `image-codecs` for flat; `craft_raw` for raw; fail-soft to a placeholder tile + warning log. |
| `modules/system` 956-line orchestrator is gnarly | Low | Split into 6 capability modules mirroring the Python seams (already AES-aligned). |
| Audio track (if added later) | Low | `craft_media` MP4 muxer supports audio; add `aac`/`flac`/`pcm` via `craft_video` when needed. |

---

## 12. Out of Scope

- The TypeScript UI under `packages/` stays as-is. It talks to the new
  `psd-api` binary over HTTP/SSE — no client-side changes required
  (endpoints and schemas preserved).
- `lint-arwaky-cli scan .` stays the gate for both `modules/` (during
  migration) and `crates/` (after). The Python modules are removed in a
  final cleanup PR after parity is green on every crate.
- Rust port of `scripts/perf_gate.py` and `scripts/ci.sh` is deferred;
  both remain Python for now.

---

## 13. Definition of Done

- `cargo build --workspace` green on Linux x86_64 + macOS aarch64.
- `cargo test --workspace` green (including CPU/GPU compositor parity).
- **`lint-arwaky-cli scan .` exits 0** on the whole tree (AES101–AES706).
- MP4 frame-hash parity on the full `fixtures/` corpus (≤ 1 frame off,
  ≤ 1/255 per-pixel diff on golden-image check).
- `psd-timelapse` CLI + `psd-api` HTTP server pass the existing end-to-end
  test suite (ported).
- p95 frame time on 4-core CI ≤ 2 s (CPU path).
- No Python on the pixel path: the only Python that remains is
  `scripts/parity_check.py` (test harness, added during the migration,
  deleted in the final cleanup PR).

---

## 14. First PR (de-risk, ~4 days)

1. Add `crates/shared` + `crates/scripting` to the workspace.
2. Port `modules/shared` → `shared` (taxonomy VOs/constants/errors,
   contract protocols, utility functions, `DATA.md` + `BACKLOG.md`).
3. Port `modules/scripting` → `scripting` (flat `capabilities_*`,
   `agent_*_orchestrator`, `contract_*`, `taxonomy_*`, `utility_*`) on
   top of `craft-psd`; rename `capabilities_psdtools_adapter.rs` →
   `capabilities_craft_psd_adapter.rs`.
4. Write `crates/scripting/tests/unit_craft_psd_adapter.rs` and
   `crates/scripting/tests/acceptance_manifest_schema.rs`: for every
   `fixtures/*.psd`, assert that the Rust layer tree + per-layer
   `rgba8()` hashes match the Python `psd-tools` output and that the
   manifest JSON matches the Python schema byte-for-byte.
5. Land as a draft PR; CI runs `cargo test` + `lint-arwaky-cli scan .` +
   the parity suite.

Once phase 1 is green, the remaining phases follow the DAG in §6.
