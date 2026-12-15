# FRD — PSD Timelapse Render

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks enforced with `lint-arwaky-cli`.

## Feature Overview

```text
Compositor SceneFrame stream
        |
        v
Agent Renderer Orchestrator (RendererAggregate::execute)
        |
        v
+--------------------------------------------------------+
| Render Context  (craft-gpu-wgpu / craft-gpu-null / CPU)|
|         |                 |                 |          |
|         v                 v                 v          |
|  Surface Manager   Frame Rasterizer    Video Encoder   |
|  (shared LRU)      (RGBA + motion blur)(craft-video    |
|                                         + craft-media) |
+--------------------------------------------------------+
```

`psd-render` (L2 feature member) consumes the Compositor's immutable `SceneFrame` stream and produces one deterministic 9:16 H.264 MP4 (or RGBA PNG sequence). Controlled by `RendererOrchestrator`, one render run processes one video sequentially at the run level: it rasterizes each scene frame (with adaptive camera-relative temporal supersampling in linear light) into raw RGBA pixels and encodes in bounded parallel windows over the frame stream. The renderer is compute-agnostic: `craft-gpu-wgpu` / `craft-gpu-device` when a hardware GPU adapter is available, `craft-gpu-null` and the software fallback otherwise, sharing one bounded surface cache regardless of backend.

## Functional Requirements

### FR-RENDERER-001: Render context and driver capability

**Description:** The Render Context capability initializes and manages the graphics compute context for one render run — probing `craft-gpu-device` / `craft-gpu-wgpu` when available, degrading to `craft-gpu-null` / CPU software fallback otherwise — and owns shader/pipeline configuration state.

#### Business Logic

- One render run binds one compute context; `probe_backend` reports the resolved backend kind (`Gpu` or `Cpu`).
- GPU unavailable, headless CI, or context creation failure degrades to the CPU software rasterizer without changing caller contracts.
- CPU-forced configuration skips GPU probing entirely and routes the whole run to the CPU software rasterizer.

#### Edge Cases

- Adapter probe returns no usable GPU → report `Cpu` backend kind, never surface an exception to the caller.
- Session acquisition at a different resolution rebinds the session cleanly.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `RenderDeviceConfigVO` (backend preference, output dimensions) |
| **Output** | `RenderSessionVO` (bound `RenderContextVO` with `RenderBackendKind`) |
| **Protocol** | `IRenderContextProtocol` |
| **Method** | `probe_backend`, `acquire_session`, `release_session` |
| **Event** | None |
| **Error** | Context creation failure → CPU fallback or typed `RendererError` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| No GPU is present in the environment | The run calls `probe_backend` | Backend kind resolves to `Cpu` |
| `acquire_session` is called with valid dimensions | Session is bound | Active `RenderSessionVO` is returned with matching dimensions |
| `release_session` is called | Session is released | Session becomes inactive deterministically |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Backend probe failure rate | 0% |

---

### FR-RENDERER-002: Texture and surface manager capability

**Description:** The Texture and Surface Manager capability resolves one cached surface identity per scene layer, owns one byte-bounded LRU surface cache regardless of backend, and reports texture identity through `surface_handle`.

#### Business Logic

- One surface cache is shared across GPU and CPU backends.
- A surface handle is the cached texture identity, resolved per scene layer.
- Memory is bounded by entries and bytes (128 MiB ceiling); eviction is LRU under the byte ceiling.
- Oversized textures (exceeding `MAX_TEXTURE_PIXELS`) or decode failures degrade to a blank 1x1 transparent surface and are not cached.
- Implements `ISurfaceDigestProtocol` to invalidate per-frame pixel digest memos at frame boundaries.

#### Edge Cases

- A layer exceeds safe decode size → a blank surface is returned, nothing is cached.
- More layers resolve than fit in the cache → LRU eviction keeps memory under the ceiling.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `SceneLayer` |
| **Output** | Resolved `image::RgbaImage` / `SurfaceHandleVO` |
| **Protocol** | `ISurfaceManagerProtocol`, `ISurfaceDigestProtocol` |
| **Method** | `resolve_layer_image`, `surface_handle`, `release`, `invalidate_digest_cache` |
| **Event** | None |
| **Error** | Decompression bomb / missing file → blank surface, not cached |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A scene layer exceeds safe decode size | The manager resolves its surface | A blank surface is returned and nothing is cached |
| More surfaces resolve than fit the byte ceiling | Surfaces are resolved repeatedly | LRU eviction keeps memory under 128 MiB |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Surface cache memory ceiling | 128 MiB (never exceeded) |

---

### FR-RENDERER-003: Frame rasterizer capability

**Description:** The Frame Rasterizer capability projects and draws all scene planes of one `SceneFrame` into raw RGBA bytes, including adaptive centered shutter sub-samples for camera-relative motion blur in linear light. Rayon parallelizes the hot pixel loops; a Normal-blend axis-aligned fast path avoids perspective warp work for static 2D planes.

#### Business Logic

- The framebuffer clears transparent `(0, 0, 0, 0)` and preserves alpha on overlay planes.
- Design planes never clip base, UI, canvas, cursor, or brush planes.
- Shutter groups rasterize 1 or 3 sub-samples per frame based on relative screen velocity and keyframe boundary detection; weighted linear-light accumulation resolves to sRGB uint8.
- Exposes `CapabilitiesRasterizerAdapter` implementing `IRasterizerProtocol` over the render path without importing compositor utilities.

#### Edge Cases

- Empty `SceneFrame` (no visible layers) produces a transparent RGBA buffer of the requested output dimensions.
- Temporal discontinuity or keyframe boundary falls back to a single shutter sample.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `SceneFrame` (or sequence of `SceneFrame` + shutter weights) |
| **Output** | `FrameBufferBytesVO` |
| **Protocol** | `IFrameRasterizerProtocol`, `IRasterizerProtocol` |
| **Method** | `rasterize`, `rasterize_batch`, `rasterize_interp`, `rasterize_batch_accumulated`, `release` |
| **Event** | None |
| **Error** | `RendererError::Rasterization` on dimension or buffer mismatch |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A valid `SceneFrame` is passed | `rasterize` is called | `FrameBufferBytesVO` has exact `width * height * 4` RGBA bytes |
| Shutter batch is passed | `rasterize_batch_accumulated` is called | Accumulated linear-light RGBA frame is returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Golden-frame pixel diff vs software baseline | <= 1/255 per channel |

---

### FR-RENDERER-004: Video encoder capability

**Description:** The Video Encoder capability converts raw RGBA frames to I420 YUV (parallel per-row via Rayon, matching BT.709 limited-range), encodes H.264 via `craft-video`, and muxes progressive faststart MP4 via `craft-media` (`Mp4Writer`), with PNG sequence support and an optional `ffmpeg-h264` fallback feature. Encoding runs on a dedicated thread via a bounded `mpsc` channel (window size 4) so rasterization of batch N+1 overlaps H.264 encoding of batch N.

#### Business Logic

- Dimensions are normalized to even integers for H.264 4:2:0 macroblock alignment.
- `start_recording` initializes the H.264 encoder (`PacketFormat::LengthPrefixed`, `RateControl::Crf`) and output target.
- `add_frame` converts RGBA → I420 and feeds frames into the encoder, writing packets to `Mp4Writer`.
- `save` flushes delayed frames, finalizes the faststart MP4 container, and returns `FilePath`.
- `cancel` aborts the active recording and removes any partial output file or directory.

#### Edge Cases

- `add_frame` or `save` called before `start_recording` returns `RendererError::VideoEncoding`.
- Symlinked output path is rejected before writing.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `RecordingParams` and raw RGBA frame slices |
| **Output** | Written MP4 file (or PNG sequence directory) `FilePath` |
| **Protocol** | `IVideoEncoderProtocol` |
| **Method** | `start_recording`, `add_frame`, `save`, `cancel`, `get_progress`, `frame_count` |
| **Event** | Progress callback updates every `PROGRESS_REPORT_INTERVAL` frames |
| **Error** | `RendererError::VideoEncoding` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Synthetic RGBA frames are streamed | `start_recording`, `add_frame`, `save` run | Valid non-empty MP4 file with `ftyp` and `moov` boxes is produced |
| `cancel` is called mid-recording | `cancel` executes | Partial output is removed and frame count resets to 0 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Valid MP4 muxing success rate | 100% |

---

### FR-RENDERER-005: Renderer orchestrator and container wiring

**Description:** `RendererOrchestrator` implements `RendererAggregate::execute` and coordinates the five injected protocols (`IRendererProtocol`, `IRenderContextProtocol`, `ISurfaceManagerProtocol`, `IFrameRasterizerProtocol`, `IVideoEncoderProtocol`). `RenderContainer` wires the concrete capabilities and exposes `build_renderer_orchestrator`. Frame batches are rasterized in parallel and streamed through a bounded `mpsc` channel to a dedicated encoder thread.

#### Business Logic

- Enforces single-active-run exclusivity via an atomic/mutex guard.
- Streams `SceneFrame` items sequentially, applying adaptive motion-blur shutter sampling, reporting progress, and checking cancellation at each frame boundary.
- Rasterizes batches of up to 4 frames in parallel via Rayon and sends ready frames through a bounded `mpsc` channel to the encoder thread so the next rasterization batch runs beside encoding.
- `RendererRequestVO::frame_stream` provides a lazy iterator; `RendererRequestVO::frames` remains for batch input.
- Rejects zero `total_frames`, `fps < 1.0`, or truncated frame streams.

#### Edge Cases

- Cancellation requested mid-stream → encoder is cancelled, partial output deleted, `RendererError::Cancelled` returned.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `RendererRequestVO` |
| **Output** | `RendererResponseVO` |
| **Protocol** | `RendererAggregate` (`IRendererProtocol`) |
| **Method** | `execute` |
| **Event** | `PipelineProgress` |
| **Error** | `RendererError` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Valid `SceneFrame` iterator is executed | `RendererAggregate::execute` runs | `RenderResultVO` is returned and MP4 exists on disk |
| Truncated frame stream is passed | `execute` finishes stream | Returns error and cleans up partial MP4 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Single-run exclusivity enforcement | 100% |

### FR-RENDERER-006: Bounded Parallel Streaming Pipeline

**Description:** The render path processes `SceneFrame`s through a bounded windowed pipeline rather than materializing or serializing all frames, mirroring the pattern used in `effectcraft-export`.

#### Business Logic

- `stream_frames` consumes the `Iterator<Item = SceneFrame>` lazily and processes frames in batches of up to 4.
- Rasterization for each batch runs in parallel via Rayon; encoded frames are sent over a bounded `sync_channel` to a dedicated encoder thread.
- The encoder thread writes frames in input order, reporting progress every `PROGRESS_REPORT_INTERVAL` frames.
- `frame_stream` on `RendererRequestVO` allows callers to avoid cloning `Vec<SceneFrame>`.

#### Edge Cases

- Truncated stream → encoder thread exits, error propagates, partial output is removed.
- Cancellation before encoding completes → encoder is cancelled, partial output is removed.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Lazy `Iterator<Item = SceneFrame>` via `RendererRequestVO::frame_stream` |
| **Output** | Written MP4 file or PNG sequence directory |
| **Protocol** | `IRendererProtocol` |
| **Method** | `render_video` |
| **Event** | `PipelineProgress` |
| **Error** | `RendererError` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Lazy frame stream of 306 frames | `RendererAggregate::execute` runs | MP4 produced without materializing all frames |
| Bounded encoder channel | Producer fills channel while encoder is busy | No unbounded memory growth; memory stays bounded |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Peak memory (decoded frames) | < 200 MB for a 1080x1920 306-frame timeline |

## Public Interface

`psd-render` exposes `RenderContainer`, `build_renderer_orchestrator`, `RendererOrchestrator` (`RendererAggregate`), `CapabilitiesRenderContext` (`IRenderContextProtocol`), `CapabilitiesSurfaceManager` (`ISurfaceManagerProtocol`), `CapabilitiesFrameRasterizer` (`IFrameRasterizerProtocol`), `CapabilitiesVideoEncoder` (`IVideoEncoderProtocol`), `CapabilitiesRendererRunner` (`IRendererProtocol`), `CapabilitiesRasterizerAdapter` (`IRasterizerProtocol`), and `ISurfaceDigestProtocol` invalidation.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Backlog | Implementation status and gaps | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
