# Full-Rust Migration Plan — psd-timelapse

> Status: draft · 2026-12-12
> Scope: port all 9 Python modules under `modules/` to a Rust cargo workspace `crates/`,
> using PhotoCraft + FilmCraft (storytold) as reference architectures and craft-libs as
> the shared dependency.
> Target: `cargo test` green on CI, no Python on the hot pixel path, MP4 output byte-identical
> to the Python pipeline on the existing fixture corpus.

---

## 1. Verdict

A full-Rust rewrite is feasible. The two hardest pieces have concrete, verified Rust
equivalents:

- **PSD parsing** — `craft-psd` (MIT/Apache, clean-room, byte-exact round-trip,
  `#![forbid(unsafe_code)]`, 15 fuzz targets). Replaces `psd-tools` + the three Python
  helpers (`capabilities_psdtools_adapter.py`, `utility_scripting_psdtools_helpers.py`,
  `utility_psd_loader.py`).
- **Video encode + MP4 mux** — `craft_media` (isobmff::Mp4Writer) + `craft_video`
  (feature-gated H.264/HEVC/ProRes/DNxHR/AV1 encoders). Replaces the `ffmpeg`
  subprocess in `utility_video_encoder.py`.

What must be written from scratch (no existing crate covers it):

| Gap | New crate | Rough effort |
|---|---|---|
| Layer classification heuristics | `psd-timelapse-classify` | ~500 LOC |
| PSD animation → timeline import | `psd-timelapse-timeline-import` | ~800 LOC |
| Keyframe → layer parameter binding | `psd-timelapse-animation-bindings` | ~600 LOC |
| Smart object content resolver | `psd-timelapse-smart-resolve` | ~400 LOC |
| GPU compositor pipeline assembly | `psd-timelapse-gpu-compositor` | ~700 LOC |
| Video encode config + mux driver | `psd-timelapse-video-encode` | ~500 LOC |
| Render queue orchestration | `psd-timelapse-render-queue` | ~400 LOC |
| Camera / view keyframes | extend `psd-timelapse-timeline-import` | ~200 LOC |

Total new-code estimate: **~4.1k LOC** of pipeline glue on top of ~**150 reusable crates**.

---

## 2. Reference Architectures

### 2.1 PhotoCraft (`/home/raka/Project/photocraft`)

PSD editor in pure Rust. We borrow:
- **PSD ↔ document round-trip** via `io` crate (`psd_to_document`, `document_to_psd`).
- **CPU composition fallback** via `compose` crate (`render`, `render_bands`, `composite_to_surface`).
- **Vector rasterization** via `vector` crate (`Rasterizer`, `CompiledVectorMask`, `path_coverage`).
- **Text rendering** via `text` crate (`FontDb`, `TextEngine`, `render::Rendered`).
- **Brush/paint engine** via `engine-paint` + `paint` (for brush-reveal animation).
- **Agent control** via `automation` (MCP server over `engine-core`).
- **WASM filter plugins** via `plugins` (optional, for future FX).

### 2.2 FilmCraft (`/home/raka/Project/filmcraft`)

NLE in pure Rust. We borrow:
- **Exact-integer timebase** (`time` crate, 254 016 000 000 ticks/s) — eliminates the
  floating-point frame-index drift that bit the Python pipeline.
- **Keyframe model** (`project` crate: `Param`, `Keyframe`, `Interpolation` with
  Bezier/AutoBezier/ContinuousBezier/EaseIn/EaseOut/Hold).
- **CPU + GPU compositor pair** (`render` + `gpu`), both driven by the same `FramePlan`,
  and cross-tested against each other — the model we use for the compositor/renderer split.
- **Export pipeline** (`export` crate: parallel render → encode → mux, with
  progress/cancel + hardware encoder registration for NVENC/VA-API).
- **MCP agent channel** (`automation` crate: `FilmcraftMcp`, `BridgeClient`).

### 2.3 craft-libs (`/home/raka/Project/craft-libs`)

Shared foundation. We depend on these crates (path-deps or published):
`craft-psd`, `craft-timeline`, `craft-ease`, `craft-gpu`, `craft-gpu-wgpu`,
`craft-gpu-null`, `craft-gpu-device`, `craft-gpu-yuv`, `craft-gpu-providers`,
`craft-cms`, `craft-color`, `craft-color-transform`, `craft-frame`, `craft-media`,
`craft-video`, `craft-y4m`, `craft-mcp-server`, `craft-control`,
`craft-image-codecs`, `craft-jpeg`, `craft-png`, `craft-tiff`.

License: MIT OR Apache-2.0 (dual). Compatible with psd-timelapse.

---

## 3. Target Workspace Layout

```
crates/
├── shared/              # 1. Port of modules/shared  (VOs, errors, constants, XDG)
├── psd/                 # 2. craft-psd wrapper + layer tree + pixel extraction
├── classify/            # 3. Layer classifier (FX / brush / drag / adjustment / text / smart)
├── timeline-import/     # 4. PSD → timeline (tracks, clips, keyframes, camera)
├── animator/            # 5. Keyframe eval + easing (port of modules/animator)
├── gpu-compositor/      # 6. wgpu compositor (port of PyOpenGL GPU path)
├── cpu-compositor/      # 7. CPU fallback (port of utility_software_rasterizer + texture registry)
├── gpu-yuv/             # 8. RGBA → NV12/P010/I420 (wraps craft_gpu_yuv)
├── video-encode/        # 9. H.264/HEVC/ProRes encode + MP4 mux (port of utility_video_encoder)
├── render-queue/        # 10. Orchestration: timeline → frames → encode → mux
├── smart-resolve/       # 11. Smart object content resolution
├── debug/               # 12. Port of modules/debug (contact sheets, scene report, safe-area)
├── system/              # 13. Port of modules/system (run lifecycle, config, workspace, evidence, progress)
├── api/                 # 14. axum HTTP + SSE + multipart (port of modules/api)
├── cli/                 # 15. CLI surface (port of modules/cli; rich → ratatui or keep simple)
└── app/                 # 16. Binary: psd-timelapse, psd-api (entry points)
```

Cargo workspace `resolver = "3"`, edition 2024, MSRV 1.95 (matches craft-libs).

---

## 4. Migration Order (DAG)

The Python import graph is not a DAG — `compositor ↔ renderer` cycle. In Rust we
break it by extracting the shared scene/math types (`SceneFrame`, `layer_model_matrix`,
`look_at`, warp, blend, `InteractionSpriteVO`) into a `shared` crate first.

```
shared ──┬──> psd ──────────────────────────────────────────────────────────────┐
         ├──> classify ──> timeline-import ──> animator ──> gpu-compositor ──┐ │
         │                                                                     │ │
         └─────────────────────────────────────────────────────────────────────┘ │
                                                                                   │
   cpu-compositor ─────────────────────────────────────────────────────────────────┤
   gpu-yuv ────────────────────────────────────────────────────────────────────────┤
   video-encode ──> render-queue ──> smart-resolve ──> debug ──> system ──> api / cli
                                                                                   │
   app <───────────────────────────────────────────────────────────────────────────┘
```

Phases:

| Phase | Crate | Depends on | Est. LOC | Effort |
|---|---|---|---|---|
| 1 | `shared` | — | 800 | 3 d |
| 2 | `psd` | shared, craft-psd | 400 | 2 d |
| 3 | `classify` | psd | 500 | 2 d |
| 4 | `timeline-import` | psd, classify, craft-timeline | 800 | 3 d |
| 5 | `animator` | shared, timeline-import, craft-ease | 900 | 3 d |
| 6 | `cpu-compositor` | shared, animator, image-codecs | 1 200 | 4 d |
| 7 | `gpu-compositor` | shared, animator, craft-gpu-wgpu | 1 000 | 5 d |
| 8 | `gpu-yuv` | craft-gpu-yuv | 200 | 1 d |
| 9 | `video-encode` | craft-media, craft-video | 500 | 3 d |
| 10 | `render-queue` | timeline-import, cpu-compositor, gpu-compositor, gpu-yuv, video-encode | 600 | 3 d |
| 11 | `smart-resolve` | psd, image-codecs | 400 | 2 d |
| 12 | `debug` | render-queue, image-codecs (png/jpeg) | 300 | 2 d |
| 13 | `system` | render-queue, tokio | 800 | 3 d |
| 14 | `api` | system, axum, tokio-tungstenite | 700 | 3 d |
| 15 | `cli` | system, clap, ratatui (optional) | 500 | 3 d |
| 16 | `app` | all | 200 | 1 d |
| — | Integration + fixture parity | — | 1 500 | 5 d |

**Total estimate: ~15 k LOC + ~2 weeks of integration.** A two-engineer team can land
phases 1–9 in ~6 weeks and phases 10–16 in the following 3 weeks.

---

## 5. Crate-by-Crate Notes

### 5.1 `shared` (port of `modules/shared`)
- VOs: `Uuid`, `FilePath`, `Duration`, `FrameCount`, `FrameRate`, `Rect2D`, `Bounds`,
  `BlendMode` (enum), `Opacity`, `PsdFilePathVO`, `ManifestPathVO`, `XDGPaths`,
  `PipelineStage` (str-enum), `PipelineProgress`, `PsdToMp4Config`.
- Errors: `CommonDomainError` hierarchy + `PipelineStateError`, `PipelineCancelledError`.
- Constants: `APP_NAME`, `DEFAULT_WIDTH=1080`, `DEFAULT_HEIGHT=1920`, `DEFAULT_FPS=30`.
- Utilities: filesystem provisioning, account storage (bcrypt/passlib → `ring::pbkdf2`
  or `pbkdf2` crate), layer-name FX detection, request-id `ContextVar` → `tokio::task_local!`.
- `logging` side-effect quarantined (no global logger at import time; use `tracing` instead).

### 5.2 `psd` (craft-psd wrapper)
- Thin `Psd` type over `craft_psd::PsdFile` with: `layer_tree()`, `iter_layers()`,
  `layer_rgba8(i)`, `layer_f32(i, canvas)`, `user_mask(i)`, `composite_rgba8()`,
  `icc_profile()`, `exif()`, `xmp()`, `adjustment(i)`, `type_layer(i)`,
  `smart_object(i)`, `vector_mask(i)`, `animation_resource()`, `timeline_descriptor()`.
- Replaces `capabilities_psdtools_adapter.py` + `utility_scripting_psdtools_helpers.py` +
  `utility_psd_loader.py` in one shot.
- Byte-budget guard (`MAX_LAYER_RASTER_PIXELS`) ported from
  `utility_scripting_geometry.py`.

### 5.3 `classify`
- `LayerClassifier` over `LayerRecord` + `LayerNode`: detect `[FX]` prefix,
  brush/drag paths (from `AnimatorManifestVO`), adjustment layer types (via
  `craft_psd::adjust::Adjustment`), text layers (`TypeLayer`), smart objects
  (`SmartObject`), group dividers.
- Output: `LayerClassificationVO` (port of Python VO) with `RevealStyle` enum
  (Brush, Drag, Fade, Hold).

### 5.4 `timeline-import`
- Maps `craft_psd::animation::{AnimationResource, FrameInfo, FrameSet, LayerFrameStates}`
  + `craft_psd::metadata::parse_shmd` into `craft_timeline::TimelineModel` impl.
- `CameraTrack` extension: pan/zoom/rotate keyframes from JSON or from
  `FrameInfo` document-timeline descriptors.
- Per-layer reveal frames from `TimelineConfigVO` + `BrushPathAnimator` /
  `DragPathAnimator` path data.

### 5.5 `animator`
- Port of `modules/animator`: `silk_ease`, `natural_arc`, `reveal frame-range math`,
  `bg_fade` (opacity dip at shot boundaries), `clip_warning` log-once latch,
  `motion_quality` keyframe continuity checks.
- `AnimatorManifestVO` written as JSON (same schema as Python `ScriptingManifest`).
- Easing via `craft_ease::Easing` / `Track<T>::sample` instead of hand-rolled Python.

### 5.6 `cpu-compositor`
- Port of `utility_software_rasterizer.py` + `utility_texture_registry.py` +
  `utility_brush_reveal.py` + `capabilities_photoshop_ui.py` + `capabilities_interaction_ui.py`.
- Uses `image` crate for pixel buffers; LRU texture registry via `lru` crate
  (keyed by layer id + transform hash).
- Scene assembly + camera projection + canvas mapping ported verbatim from Python
  (`capabilities_camera_projection.py`, `capabilities_canvas_mapping.py`).
- Cross-tested against `gpu-compositor` (see phase 10).

### 5.7 `gpu-compositor`
- Port of `utility_gpu_rasterizer.py` (EGL/OpenGL pipeline → wgpu).
- `GpuCompositor` over `craft_gpu_wgpu::WgpuProvider` with
  `craft_gpu_providers::PremulCompositeProvider` + `MaskProvider`.
- WGSL shaders for: 2.5D plane transforms, brush-reveal masks, camera-relative
  motion blur (FBO accumulation ported from `utility_gpu_rasterizer.py`),
  blend-mode factors (multiply/screen/overlay/color_burn — see
  `psd-timelapse-gl-blend-factor-pair-bug` memory for the CPU/GPU parity fix).
- `gpu-null` adapter for CI/headless; `gpu-device` for adapter selection
  (Auto/HP/LP/software) — replaces `PSD_RASTER_BACKEND` env-var logic.

### 5.8 `gpu-yuv`
- Wraps `craft_gpu_yuv::Converter`: RGBA8 → NV12/P010/I420 with BT.601/709/2020
  matrix + limited/full range. Driven by the `ColorInfo` in `craft_frame`.

### 5.9 `video-encode`
- Port of `utility_video_encoder.py` (ffmpeg subprocess → in-process Rust).
- `VideoEncoder` trait (mirrors `filmcraft::export::VideoEncoder`) with
  built-in H.264 via `craft_video::h264::Encoder`; optional HEVC/ProRes/DNxHR
  feature flags; hardware-encoder registration (NVENC/VA-API/AMF) via
  `craft_video` platform hooks.
- `isobmff::Mp4Writer` for muxing; `craft_y4m` for an optional raw-frame
  debug dump path.
- Progress + cancel callbacks via `tokio::select!` on a `CancellationToken`.

### 5.10 `render-queue`
- Orchestration: take `TimelineModel` + `FrameServer`, iterate frames, call
  `cpu-compositor` or `gpu-compositor` (selected by `RenderBackendKind`),
  pipe through `gpu-yuv`, feed `video-encode`.
- Parallelism: 2–4 frame workers (Tokio tasks) with a bounded `FrameCache`
  from `craft_timeline` to cap memory.
- Progress reporting: monotonic `ProgressSnapshot` ported from
  `capabilities_system_progress.py`.

### 5.11 `smart-resolve`
- For `SmartObject` layers: resolve the embedded/linked file (PSD, PNG, JPEG,
  AI, PDF), recursively `craft_psd` for embedded PSD, `image-codecs` for flat,
  rasterize via `cpu-compositor` or `gpu-compositor` at the placement size
  given by `SmartObject.quad`.

### 5.12 `debug`
- Port of `modules/debug`: contact sheets (PNG grid via `image` crate),
  scene report (JSON), safe-area overlay, cursor/brush frame rendering.

### 5.13 `system`
- Port of `modules/system`: 9-step run lifecycle, JSON config, XDG run dirs,
  monotonic stage progress, JSONL evidence, rotating log.
- `SystemOrchestrator` (the 969-line Python file) split into
  `SystemOrchestrator` + 6 capability modules mirroring the Python seams.

### 5.14 `api`
- `axum` replaces `FastAPI`/`uvicorn`; `axum::extract::multipart` for PSD
  upload; `tokio-tungstenite` or `axum` SSE for `/renders/{id}/events`;
  `tower` middleware for request-id + CORS.
- Pydantic OpenAPI shapes → `utoipa` (OpenAPI 3.1) or `schemars` + manual
  `Json` types.
- Auth: `jsonwebtoken` + `ring` for bearer/CSRF.

### 5.15 `cli`
- `clap` v4 for arg parsing (replaces `argparse`-style dispatch in
  `root_cli_main_entry.py`).
- `ratatui` for the interactive studio surface (optional; the Python version
  uses `rich`).
- `SystemCommand`, `ScriptingCommand`, `AnimatorCommand`, `DebugCommand`,
  `DiagnosticsCommand`, `InteractiveCommand` ported one-to-one.

### 5.16 `app`
- Two binaries: `psd-timelapse` (CLI) and `psd-api` (HTTP server).
- `tokio::main` for both; shared `SystemContainer` / `ScriptingContainer` /
  `AnimatorContainer` / `CompositorContainer` / `RendererContainer` /
  `DebugContainer` wiring ported from `modules/root_*_main_entry.py`.

---

## 6. Toolchain & CI

- **Rust**: 1.95+, edition 2024, `resolver = "3"`.
- **Lint**: `cargo clippy --all-targets --workspace -- -D warnings`,
  `cargo fmt --all`.
- **Safety**: `#![forbid(unsafe_code)]` in every crate except the
  `gpu-compositor` (which uses `wgpu`'s safe API — also clean-room).
- **Tests**: `cargo test --workspace`; cross-test CPU vs GPU compositor
  parity on a fixed fixture set (golden-image diff < 1/255 per pixel).
- **Parity gate**: run the Python pipeline (current `modules/`) and the
  Rust pipeline on the same fixtures; MP4 frame hashes must match.
  `scripts/parity_check.py` drives this (kept in Python as a test harness
  until the last Python module ships).
- **Perf gate**: `scripts/perf_gate.py` (Python) extended to run the Rust
  `render-queue` benchmark; target p95 < 2 s/frame on 4-core CI (matches
  the existing Python target).
- **MCP gate**: `psd-timelapse` exposes an MCP server (via
  `craft_mcp_server`) — the `psd-timelapse-mcp` binary (optional, phase 16+).

---

## 7. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| `craft_video` H.264 encoder quality < ffmpeg libx264 | Medium | Feature-flag: `rust-h264` (default) + `ffmpeg-h264` (fallback subprocess). Gate on PSNR > 38 dB on fixture corpus. |
| wgpu on headless CI (no GPU) | High | `gpu-null` for tests; `gpu-device` selects software adapter. GPU path runs only on GPU runners; CPU path is the CI baseline. |
| craft-libs crates still young (workspace 0.1.0) | Medium | Path-deps pinned to `rev` in `Cargo.toml`; vendor into the workspace if upstream moves fast. |
| Motion-blur parity (Python GPU vs Rust wgpu) | Medium | Cross-test both CPU + GPU on identical frames; golden-image diff. |
| `SmartObject` resolution for linked (non-embedded) files | Low | `image-codecs` for flat; `craft_raw` for raw; fail-soft to a placeholder tile + warning log. |
| `modules/system` 969-line orchestrator is gnarly | Low | Split into 6 capability modules during port (mirrors the existing seams). |
| Audio track (if added later) | Low | `craft_media` MP4 muxer supports audio; add `aac`/`flac`/`pcm` via `craft_video` when needed. |

---

## 8. Out of Scope (this migration)

- The TypeScript UI under `packages/` stays as-is. It talks to the new
  `psd-api` binary over HTTP/SSE — no client-side changes required
  (endpoints and schemas preserved).
- `lint-arwaky-cli` scan of the Python tree is replaced by `cargo clippy` +
  `cargo fmt`. The Python modules are removed in a final cleanup PR after
  parity is green.
- Rust port of `scripts/perf_gate.py` and `scripts/ci.sh` is deferred;
  both remain Python for now.

---

## 9. Definition of Done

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

## 10. First PR (de-risk)

1. Add `crates/shared` + `crates/psd` to the workspace.
2. Port `modules/shared` → `shared` (VOs, errors, constants, utilities).
3. Port `modules/scripting` (PSD adapter + classifier + timeline calculator)
   → `psd` + `classify` + `timeline-import`.
4. Write `tests/parity/psd_parse.rs`: assert that for every `fixtures/*.psd`,
   the Rust layer tree + per-layer `rgba8()` hashes match the Python
   `psd-tools` output.
5. Land as a draft PR; CI runs `cargo test` + the parity suite.

This first PR is ~2 days of work and de-risks the whole migration.
Once it's green, the remaining phases follow the DAG in §4.
