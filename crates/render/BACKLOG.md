# BACKLOG — Render (`psd-render`)

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-13

## Progress Overview

Ported `modules/renderer` into `crates/render` (`psd-render`, L2 composition root) on `craft-gpu*`, `craft-gpu-yuv`, `craft-media`, `craft-video`, and `wgpu`:

- **Cycle break (§5)**: `crates/render` depends only on `psd-shared` and `psd-compositor` (zero `render` imports in `compositor`). `CapabilitiesRasterizerAdapter` implements `psd_compositor::IRasterizerProtocol` without importing `compositor::utility_*`; `CapabilitiesRendererRunner` implements `psd_compositor::ISurfaceDigestProtocol` to expose `invalidate_digest_cache`. `taxonomy_renderer_warp_vo` is deleted in Rust (warp math lives in `psd_compositor::taxonomy_compositor_warp_vo`); `InteractionSpriteVO` is re-exported from `psd_compositor`.
- **Native Rust MP4/H.264 encode (§11)**: `CapabilitiesVideoEncoder` encodes RGBA frames via `craft_gpu_yuv::cpu::convert` + `craft_video::h264::Encoder` (`PacketFormat::LengthPrefixed`) and muxes progressive faststart MP4 via `craft_media::isobmff::Mp4Writer`. The `ffmpeg-h264` fallback feature and argument builder are preserved in `utility_encode_args.rs`.
- **Headless CI support**: `CapabilitiesRenderContext` probes `craft-gpu-device` / `craft-gpu-wgpu` and degrades cleanly to `craft-gpu-null` (`NullContext`) + CPU software fallback on headless runners.
- **Known AES404 gap (documented)**: four `utility_*` files remain in-crate under `crates/render/src/` (`utility_gpu_rasterizer.rs`, `utility_gpu_shaders.rs` — split from the 965-line Python file to stay under AES301's 1000-line ceiling — plus `utility_camera_relative_motion_blur.rs` and `utility_encode_args.rs`), matching the Python tree's feature-local `utility_*` files. Moving feature-local utilities into `crates/shared` is deferred and tracked workspace-wide.

In Progress: None. Blocked: None.

## Backlog Status

### FR-RENDERER-001: Render context and driver capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesRenderContext` behind `IRenderContextProtocol` with `craft-gpu-device` / `craft-gpu-wgpu` probing and `craft-gpu-null` / CPU fallback. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-RENDERER-002: Texture and surface manager capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSurfaceManager` behind `ISurfaceManagerProtocol` with byte-bounded LRU cache (128 MiB ceiling), header-only bomb check, and `ISurfaceDigestProtocol` invalidation. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-RENDERER-003: Frame rasterizer capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesFrameRasterizer` (`IFrameRasterizerProtocol`), `CapabilitiesRasterizerAdapter` (`IRasterizerProtocol`), `utility_gpu_rasterizer.rs`, `utility_gpu_shaders.rs`, and `utility_camera_relative_motion_blur.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-RENDERER-004: Video encoder capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesVideoEncoder` (`IVideoEncoderProtocol`) on `craft-gpu-yuv` + `craft-video` H.264 + `craft-media` `Mp4Writer`, with `utility_encode_args.rs` preserving the `ffmpeg-h264` fallback. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-RENDERER-005: Renderer orchestrator and container wiring

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `RendererOrchestrator` (5 injected protocols, single `execute` on `RendererAggregate`), `CapabilitiesRendererRunner`, and `RenderContainer` (`build_renderer_orchestrator`). |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
