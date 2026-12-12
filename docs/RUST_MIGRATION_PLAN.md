# Full-Rust Migration Plan — psd-timelapse

> Status: draft · 2026-12-12 · **rev 2**
> Scope: port all 9 Python modules under `modules/` to a Rust cargo workspace
> `crates/`, **one crate per Python module** (9 crates), using PhotoCraft +
> FilmCraft (storytold) as reference architectures and craft-libs as the
> shared dependency.
> Target: `cargo test` green on CI, no Python on the hot pixel path, MP4 output
> byte-identical to the Python pipeline on the existing fixture corpus.

---

## 0. Revision History

- **rev 2 (2026-12-12)** — collapsed to 9 crates, one per Python module, as
  specified by Raka. Removed the 7 extra internal crates (`psd`, `classify`,
  `timeline-import`, `gpu-yuv`, `video-encode`, `render-queue`, `smart-resolve`)
  and the `app` binary crate. Internal submodules live inside the 9 crates.
- **rev 1** — 16-crate layout; superseded.

---

## 1. Verdict

A full-Rust rewrite is feasible. The two hardest pieces have concrete,
verified Rust equivalents:

- **PSD parsing** — `craft-psd` (MIT/Apache, clean-room, byte-exact round-trip,
  `#![forbid(unsafe_code)]`, 15 fuzz targets). Replaces `psd-tools` + the
  three Python helpers (`capabilities_psdtools_adapter.py`,
  `utility_scripting_psdtools_helpers.py`, `utility_psd_loader.py`).
- **Video encode + MP4 mux** — `craft_media` (`isobmff::Mp4Writer`) +
  `craft_video` (feature-gated H.264/HEVC/ProRes/DNxHR/AV1 encoders).
  Replaces the `ffmpeg` subprocess in `utility_video_encoder.py`.

Everything else is a port of existing Python logic. The total new-code volume
is **~15 k LOC** distributed across the 9 crates below.

---

## 2. Target Workspace Layout (9 crates, one per Python module)

```
crates/
├── shared/      # ← modules/shared       (VOs, errors, constants, XDG paths, account store)
├── scripting/   # ← modules/scripting   (PSD parse, classify, timeline, manifest, craft-psd)
├── animator/    # ← modules/animator    (keyframe eval, easing, brush/drag paths)
├── compositor/  # ← modules/compositor  (scene assembly, camera, UI chrome, CPU raster)
├── render/      # ← modules/renderer    (GPU wgpu raster, FBO motion blur, video encode)
├── debug/       # ← modules/debug       (contact sheets, scene report, safe-area)
├── system/      # ← modules/system      (run lifecycle, config, workspace, evidence, progress)
├── cli/         # ← modules/cli + modules/root_cli_main_entry.py
└── api/         # ← modules/api + modules/root_api_main_entry.py
```

Cargo workspace `resolver = "3"`, edition 2024, MSRV 1.95 (matches craft-libs).

### Binary targets

The `cli` and `api` crates each ship a binary:

- `crates/cli` → `src/main.rs` → binary `psd-timelapse`
- `crates/api` → `src/main.rs` → binary `psd-api`

No separate `app` crate.

---

## 3. Python → Rust Mapping (1:1)

| Python module | Rust crate | What moves into it |
|---|---|---|
| `modules/shared/` | `crates/shared` | All VOs, errors, constants, XDG paths, account store, FX-layer name check, request-id context |
| `modules/scripting/` | `crates/scripting` | `ScriptingOrchestrator`, PSD adapter (now `craft-psd`), layer classifier, timeline calculator, manifest writer, geometry utilities, byte-budget guard |
| `modules/animator/` | `crates/animator` | `AnimatorOrchestrator`, brush/drag path animators, `silk_ease`, `natural_arc`, bg-fade, clip-warning latch, motion-quality checks |
| `modules/compositor/` | `crates/compositor` | `CompositorOrchestrator`, scene assembly, camera projection, canvas mapping, design mockup, Photoshop/interaction UI, CPU software rasterizer, brush reveal, texture LRU, blend-modes (CPU) |
| `modules/renderer/` | `crates/render` | `RendererOrchestrator`, frame rasterizer, wgpu GPU pipeline, FBO motion blur, PBO readback, YUV conversion, video encoder (H.264/HEVC/ProRes + MP4 mux), render-context backend selection |
| `modules/debug/` | `crates/debug` | `DebugOrchestrator`, contact sheets, scene report, safe-area overlay, cursor/brush frame rendering |
| `modules/system/` | `crates/system` | `SystemOrchestrator` (9-step lifecycle), JSON config, XDG run dirs, progress, JSONL evidence, rotating log, orphan cleanup |
| `modules/cli/` | `crates/cli` | `SystemCommand`, `ScriptingCommand`, `AnimatorCommand`, `DebugCommand`, `DiagnosticsCommand`, `InteractiveCommand` (clap + optional ratatui) |
| `modules/api/` | `crates/api` | `ApiController`, run/events/inspect/upload/output/auth/request controllers, SSE, multipart, bearer/CSRF, output-path confinement, request-id middleware |

Plus `modules/root_cli_main_entry.py` → `crates/cli/src/main.rs`,
`modules/root_api_main_entry.py` → `crates/api/src/main.rs`.

---

## 4. Internal Module Layout (inside each crate)

Each crate mirrors the Python module's AES 7-layer structure (agent,
capabilities, contract, root, surface, taxonomy, utility). Rust module names
drop the prefix but keep the role:

```
crates/scripting/
├── Cargo.toml
├── src/
│   ├── lib.rs
│   ├── agent.rs            # ScriptingOrchestrator
│   ├── capabilities/
│   │   ├── mod.rs
│   │   ├── runner.rs
│   │   ├── psd_adapter.rs      # craft-psd wrapper
│   │   ├── layer_classifier.rs
│   │   ├── timeline_calculator.rs
│   │   └── manifest_writer.rs
│   ├── contract.rs       # ScriptingAggregate + protocols
│   ├── root.rs           # ScriptingContainer
│   ├── taxonomy/
│   │   ├── vo.rs
│   │   ├── manifest_vo.rs
│   │   ├── entity.rs
│   │   ├── constant.rs
│   │   └── error.rs
│   └── utility/
│       ├── geometry.rs
│       └── classification.rs
└── tests/
```

Same pattern for the other 8 crates. This keeps the AES layer boundaries
intact in Rust, so `lint-arwaky-cli` (or a Rust equivalent) can still scan
the tree.

---

## 5. Migration Order (DAG, 9 phases)

The Python import graph has a `compositor ↔ renderer` cycle. We break it in
two ways:

1. **Shared scene/math types** (`SceneFrame`, `layer_model_matrix`, `look_at`,
   warp, blend, `InteractionSpriteVO`) land in `crates/shared` first.
2. **`compositor` owns CPU raster; `render` owns GPU raster + video encode.**
   `compositor` does not import `render` for types (uses `shared` only).
   `render` may import `compositor`'s public CPU-raster trait if needed,
   but the FFI surface stays thin.

```
shared ──┬──> scripting ──> animator ──> compositor ──> render ──> debug ──> system ──> cli / api
         │                                                              │
         └──────────────────────────────────────────────────────────────┘
```

Phases (one PR per phase, in order):

| Phase | Crate | Depends on | Est. LOC | Effort |
|---|---|---|---|---|
| 1 | `shared` | — | 900 | 3 d |
| 2 | `scripting` | shared, `craft-psd` | 1 200 | 4 d |
| 3 | `animator` | shared, scripting | 1 000 | 3 d |
| 4 | `compositor` | shared, scripting, animator | 2 500 | 7 d |
| 5 | `render` | shared, compositor | 2 500 | 8 d |
| 6 | `debug` | shared, scripting, animator, compositor, render | 500 | 2 d |
| 7 | `system` | shared, compositor, render | 1 200 | 4 d |
| 8 | `cli` | shared, scripting, animator, compositor, render, debug, system | 800 | 3 d |
| 9 | `api` | shared, scripting, system | 1 000 | 3 d |
| — | Integration + fixture parity | all | 1 500 | 5 d |

**Total: ~13.1 k LOC + 5 days of integration ≈ 41 working days.**
One engineer can land this in ~8–9 weeks; two engineers in ~5 weeks.

---

## 6. Crate-by-Crate Notes

### 6.1 `shared` (port of `modules/shared`)
- VOs: `Uuid`, `FilePath`, `Duration`, `FrameCount`, `FrameRate`, `Rect2D`,
  `Bounds`, `BlendMode` (enum), `Opacity`, `PsdFilePathVO`, `ManifestPathVO`,
  `XDGPaths`, `PipelineStage` (str-enum), `PipelineProgress`,
  `PsdToMp4Config`.
- **Scene/math types** that both `compositor` and `render` need:
  `SceneFrame`, `SceneLayer`, `CameraState`, `SceneTransform`,
  `Vector3` / `Scale3` / `Rotation3`, `layer_model_matrix()`, `look_at()`,
  `InteractionSpriteVO`, `warp` math.
- Errors: `CommonDomainError` hierarchy + `PipelineStateError`,
  `PipelineCancelledError`.
- Constants: `APP_NAME`, `DEFAULT_WIDTH=1080`, `DEFAULT_HEIGHT=1920`,
  `DEFAULT_FPS=30`.
- Utilities: filesystem provisioning, account storage (`ring` PBKDF2 or
  `pbkdf2` crate), layer-name FX detection, request-id `ContextVar` →
  `tokio::task_local!`.
- `tracing` replaces `logging`; no global-logger side-effect at import time.

### 6.2 `scripting` (port of `modules/scripting`)
- `craft-psd` wrapper: `PsdFile::from_bytes`, `layer_tree`, `iter_layers`,
  `layer.rgba8()`, `layer_f32(i, canvas)`, `user_mask(i)`, `composite_rgba8`,
  `icc_profile`, `exif`, `xmp`, `adjustment(i)`, `type_layer(i)`,
  `smart_object(i)`, `vector_mask(i)`, `animation_resource`,
  `timeline_descriptor`.
- Layer classifier: FX / brush / drag / adjustment / text / smart-object /
  group, over `craft_psd::LayerRecord` + `LayerNode`.
- Timeline calculator: maps `AnimationResource` + `TimelineInfo` into
  `craft_timeline::TimelineModel`; `CameraTrack` extension for pan/zoom/rotate.
- Manifest writer: JSON output identical to the Python `ScriptingManifest`
  schema (parity-checked).
- Byte-budget guard (`MAX_LAYER_RASTER_PIXELS`) ported from
  `utility_scripting_geometry.py`.

### 6.3 `animator` (port of `modules/animator`)
- `silk_ease`, `natural_arc`, reveal frame-range math, bg-fade, clip-warning
  log-once latch, motion-quality keyframe continuity checks.
- Brush/drag path animators (port of `capabilities_brush_path.py`,
  `capabilities_drag_path.py`).
- Easing via `craft_ease::Easing` / `Track<T>::sample` instead of hand-rolled
  Python (same math, Rust speed).
- `AnimatorManifestVO` written as JSON (same schema as Python
  `AnimatorManifestVO`).

### 6.4 `compositor` (port of `modules/compositor`)
- `CompositorOrchestrator`, scene assembly, camera projection, canvas
  mapping, design mockup, Photoshop UI, interaction UI.
- **CPU software rasterizer** (port of `utility_software_rasterizer.py` +
  `utility_texture_registry.py` + `utility_brush_reveal.py`), `image` crate
  for pixel buffers, `lru` crate for the texture registry.
- CPU blend-modes (multiply/screen/overlay/color_burn) — the parity fix from
  the Python `gl-blend-factor-pair-bug` memory.
- Does **not** import `render` for types; uses `shared` only.

### 6.5 `render` (port of `modules/renderer`)
- `RendererOrchestrator`, frame rasterizer trait, render-context backend
  selection (replaces `PSD_RASTER_BACKEND` env-var logic with
  `craft_gpu_device` adapter selection: Auto/HP/LP/software).
- **GPU wgpu pipeline** (port of `utility_gpu_rasterizer.py`):
  `craft_gpu_wgpu::WgpuProvider` + `craft_gpu_providers::PremulCompositeProvider`
  + `MaskProvider`. WGSL shaders for 2.5D plane transforms, brush-reveal
  masks, camera-relative motion blur (FBO accumulation), blend-mode factors.
- **YUV conversion** (in-crate, not a separate crate):
  `craft_gpu_yuv::Converter` for RGBA8 → NV12/P010/I420 with
  BT.601/709/2020 matrix + limited/full range.
- **Video encoder + MP4 mux** (in-crate, not a separate crate):
  `craft_media::isobmff::Mp4Writer` + `craft_video` feature-gated encoders
  (H.264 default; HEVC/ProRes/DNxHR/AV1 optional; hardware-encoder
  registration via `craft_video` platform hooks for NVENC/VA-API/AMF).
- `gpu-null` adapter for CI/headless; software fallback is the CI baseline.
- Progress + cancel via `tokio::select!` on a `CancellationToken`.

### 6.6 `debug` (port of `modules/debug`)
- `DebugOrchestrator`, contact sheets (PNG grid via `image` crate),
  scene report (JSON), safe-area overlay, cursor/brush frame rendering.

### 6.7 `system` (port of `modules/system`)
- `SystemOrchestrator` (the 969-line Python file) split into
  `SystemOrchestrator` + 6 capability modules mirroring the Python seams
  (pipeline, configuration, workspace, progress, evidence, logging).
- XDG run dirs, JSON config, JSONL evidence, rotating log
  (`tracing-appender`), orphan cleanup.

### 6.8 `cli` (port of `modules/cli` + `modules/root_cli_main_entry.py`)
- `clap` v4 for arg parsing (replaces `argparse`-style dispatch).
- `ratatui` for the interactive studio surface (optional; the Python version
  uses `rich`).
- `SystemCommand`, `ScriptingCommand`, `AnimatorCommand`, `DebugCommand`,
  `DiagnosticsCommand`, `InteractiveCommand` ported one-to-one.
- `src/main.rs` → binary `psd-timelapse`.

### 6.9 `api` (port of `modules/api` + `modules/root_api_main_entry.py`)
- `axum` replaces `FastAPI`/`uvicorn`; `axum::extract::multipart` for PSD
  upload; `axum` SSE for `/renders/{id}/events`; `tower` middleware for
  request-id + CORS.
- Pydantic OpenAPI shapes → `utoipa` (OpenAPI 3.1) or `schemars` + manual
  `Json` types.
- Auth: `jsonwebtoken` + `ring` for bearer/CSRF.
- Output-path confinement (`utility_common_output_policy.py`) ported.
- `src/main.rs` → binary `psd-api`.

---

## 7. Reference Architectures (what we borrow)

### 7.1 PhotoCraft (`/home/raka/Project/photocraft`)
- **PSD ↔ document round-trip** via `io` crate (`psd_to_document`,
  `document_to_psd`).
- **CPU composition fallback** via `compose` crate.
- **Vector rasterization** via `vector` crate.
- **Text rendering** via `text` crate.
- **Brush/paint engine** via `engine-paint` + `paint` (for brush-reveal
  animation in `compositor`).
- **Agent control** via `automation` (MCP server over `engine-core`) — used
  in `api` for the optional MCP endpoint.

### 7.2 FilmCraft (`/home/raka/Project/filmcraft`)
- **Exact-integer timebase** (`time` crate, 254 016 000 000 ticks/s) —
  eliminates floating-point frame-index drift.
- **Keyframe model** (`project` crate: `Param`, `Keyframe`, `Interpolation`)
  — reused by `animator`.
- **CPU + GPU compositor pair** (`render` + `gpu`), both driven by the same
  `FramePlan`, cross-tested against each other — the model we use for the
  `compositor` (CPU) + `render` (GPU) split.
- **Export pipeline** (`export` crate: parallel render → encode → mux, with
  progress/cancel + hardware encoder registration) — the template for
  `render`.
- **MCP agent channel** (`automation` crate) — optional `api` feature.

### 7.3 craft-libs (`/home/raka/Project/craft-libs`)
Shared foundation (path-deps or published, pinned to `rev`):
`craft-psd`, `craft-timeline`, `craft-ease`, `craft-gpu`,
`craft-gpu-wgpu`, `craft-gpu-null`, `craft-gpu-device`, `craft-gpu-yuv`,
`craft-gpu-providers`, `craft-cms`, `craft-color`, `craft-color-transform`,
`craft-frame`, `craft-media`, `craft-video`, `craft-y4m`,
`craft-mcp-server`, `craft-control`, `craft-image-codecs`, `craft-jpeg`,
`craft-png`, `craft-tiff`.

License: MIT OR Apache-2.0 (dual).

---

## 8. Toolchain & CI

- **Rust**: 1.95+, edition 2024, `resolver = "3"`.
- **Lint**: `cargo clippy --all-targets --workspace -- -D warnings`,
  `cargo fmt --all`.
- **Safety**: `#![forbid(unsafe_code)]` in every crate. `wgpu`'s API is
  safe; no `unsafe` blocks needed.
- **Tests**: `cargo test --workspace`; cross-test CPU (`compositor`) vs GPU
  (`render`) compositor parity on a fixed fixture set (golden-image diff
  < 1/255 per pixel).
- **Parity gate**: run the Python pipeline (current `modules/`) and the Rust
  pipeline on the same fixtures; MP4 frame hashes must match.
  `scripts/parity_check.py` drives this (kept in Python as a test harness
  until the last Python module ships).
- **Perf gate**: `scripts/perf_gate.py` (Python) extended to run the Rust
  `render` benchmark; target p95 < 2 s/frame on 4-core CI (matches the
  existing Python target).
- **MCP gate** (optional): `psd-timelapse` exposes an MCP server (via
  `craft_mcp_server`) — feature-flagged in the `api` crate.

---

## 9. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| `craft_video` H.264 quality < ffmpeg libx264 | Medium | Feature-flag: `rust-h264` (default) + `ffmpeg-h264` (fallback subprocess). Gate on PSNR > 38 dB on fixture corpus. |
| wgpu on headless CI (no GPU) | High | `gpu-null` for tests; `gpu-device` selects software adapter. GPU path runs only on GPU runners; CPU path is the CI baseline. |
| craft-libs crates still young (workspace 0.1.0) | Medium | Path-deps pinned to `rev` in `Cargo.toml`; vendor into the workspace if upstream moves fast. |
| Motion-blur parity (Python GPU vs Rust wgpu) | Medium | Cross-test both CPU + GPU on identical frames; golden-image diff. |
| `SmartObject` resolution for linked (non-embedded) files | Low | `image-codecs` for flat; `craft_raw` for raw; fail-soft to a placeholder tile + warning log. |
| `modules/system` 969-line orchestrator is gnarly | Low | Split into 6 capability modules during port (mirrors the existing seams). |
| Audio track (if added later) | Low | `craft_media` MP4 muxer supports audio; add `aac`/`flac`/`pcm` via `craft_video` when needed. |

---

## 10. Out of Scope (this migration)

- The TypeScript UI under `packages/` stays as-is. It talks to the new
  `psd-api` binary over HTTP/SSE — no client-side changes required
  (endpoints and schemas preserved).
- `lint-arwaky-cli` scan of the Python tree is replaced by `cargo clippy` +
  `cargo fmt`. The Python modules are removed in a final cleanup PR after
  parity is green.
- Rust port of `scripts/perf_gate.py` and `scripts/ci.sh` is deferred;
  both remain Python for now.

---

## 11. Definition of Done

- `cargo build --workspace` green on Linux x86_64 + macOS aarch64.
- `cargo test --workspace` green (including CPU/GPU compositor parity).
- MP4 frame-hash parity on the full `fixtures/` corpus (≤ 1 frame off,
  ≤ 1/255 per-pixel diff on golden-image check).
- `psd-timelapse` CLI + `psd-api` HTTP server pass the existing end-to-end
  test suite (ported).
- p95 frame time on 4-core CI ≤ 2 s (CPU path).
- No Python on the pixel path: the only Python that remains is
  `scripts/parity_check.py` (test harness, deleted in the final cleanup PR).

---

## 12. First PR (de-risk, ~4 days)

1. Add `crates/shared` + `crates/scripting` to the workspace.
2. Port `modules/shared` → `shared` (VOs, errors, constants, scene/math
   types, utilities).
3. Port `modules/scripting` → `scripting` (PSD adapter on `craft-psd`,
   classifier, timeline calculator, manifest writer, geometry utilities).
4. Write `crates/scripting/tests/parity_psd_parse.rs`: for every
   `fixtures/*.psd`, assert that the Rust layer tree + per-layer
   `rgba8()` hashes match the Python `psd-tools` output.
5. Land as a draft PR; CI runs `cargo test` + the parity suite.

Once phase 1 is green, the remaining phases follow the DAG in §5.
