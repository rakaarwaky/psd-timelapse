# FRD — PSD Timelapse Renderer

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

```text
Compositor SceneFrame stream
        |
        v
Agent Renderer Orchestrator
        |
        v
+---------------------------------------------+
| Render Context  (one bound compute context) |
|         |            |            |          |
|         v            v            v          |
|  Surface Manager  Rasterizer  Encoder        |
|  (shared cache)   (RGBA frames) (FFmpeg MP4) |
+---------------------------------------------+
```

The Renderer consumes the Compositor's immutable `SceneFrame` stream and produces one deterministic 9:16 H.264 MP4. Controlled by one Agent Renderer Orchestrator, one render run processes exactly one video sequentially: it rasterizes each scene frame into raw RGBA pixels and streams them into FFmpeg in monotonic frame order. The renderer is compute-agnostic: a headless surfaceless EGL/PyOpenGL GPU context when available, falling back to an equivalent Pillow CPU software rasterizer without hardcoded device assumptions; one surface cache is shared regardless of backend.

## Functional Requirements

### FR-RENDERER-001: Render context and driver capability

**Description:** The Render Context capability initializes and manages the graphics compute context for one render run — headless surfaceless EGL/PyOpenGL on GPU when available, Pillow CPU software fallback otherwise — and owns shader compilation state.

#### Business Logic

- One render run binds exactly one compute context; probe_backend reports the resolved backend kind.
- GPU unavailable or context creation failure degrades to the CPU software rasterizer without changing caller contracts.
- CPU-forced configuration skips GPU probing entirely and routes the whole run to the CPU software rasterizer.

#### Edge Cases

- EGL context creation fails → degrade to CPU without changing contracts.
- Backend probe returns no usable GPU → report CPU backend kind, never surface an exception to the caller.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Render device configuration (backend preference, output dimensions) |
| **Output** | Bound compute context (GPU or CPU backend kind) |
| **Protocol** | `IRenderContextProtocol` |
| **Method** | `probe_backend`, `acquire_session`, `release_session` |
| **Event** | None |
| **Error** | Context creation failure → CPU fallback (no exception raised to the caller) |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| No GPU is present in the environment | The run calls probe_backend | Backend kind resolves to CPU |
| EGL context creation fails during session acquisition | The run requests a compute session | It degrades to the CPU software rasterizer without raising |
| CPU-forced configuration is active | The run starts | GPU probing is skipped entirely |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Backend probe failure rate | 0% |

---

### FR-RENDERER-002: Texture and surface manager capability

**Description:** The Texture and Surface Manager capability resolves one cached surface identity per scene layer, owns one surface cache regardless of backend, and reports texture identity through `surface_handle`.

#### Business Logic

- One surface cache is shared across GPU texture and CPU Pillow image backends.
- A surface handle is the cached texture identity, resolved per scene layer.
- Memory is bounded by entries and bytes (128 MiB ceiling); eviction is LRU under the byte ceiling.
- A decompression bomb degrades to a blank surface and is not cached.

#### Edge Cases

- A layer exceeds safe decode size → a blank surface is returned, nothing is cached.
- More layers resolve than fit in the cache → LRU eviction keeps memory under the ceiling.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Scene layer |
| **Output** | Resolved RGBA image / `SurfaceHandleVO` |
| **Protocol** | `ISurfaceManagerProtocol` |
| **Method** | `resolve_layer_image`, `surface_handle`, `release` |
| **Event** | None |
| **Error** | Decompression bomb → blank surface, not cached |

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

**Description:** The Frame Rasterizer capability projects and draws all scene planes of one `SceneFrame` into raw RGBA bytes, including shutter sub-samples for motion blur when requested.

#### Business Logic

- The framebuffer clears transparent `(0, 0, 0, 0)` and preserves alpha on overlay planes.
- Design planes never clip base, UI, canvas, cursor, or brush planes; design clipping is compositor-side silhouette masking.
- Non-design planes keep source pixels unclipped, pixel-for-pixel.
- Shutter groups rasterize N sub-samples per frame; a single accumulated frame resolves from weighted linear-light blending on GPU (one readback), sequential plus numpy accumulation on CPU.
- GL resources are released deterministically on the GPU path when a render fails.

#### Edge Cases

- Render fails mid-frame → backend released, original error preserved.
- A 3- or 5-sample shutter group missing previous/following frames raises a validation error before rasterization.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | SceneFrame (or shutter group of scene frames plus weights) |
| **Output** | Raw RGBA bytes (`FrameBufferBytesVO`) |
| **Protocol** | `IFrameRasterizerProtocol` |
| **Method** | `rasterize`, `rasterize_batch`, `rasterize_batch_np`, `rasterize_interp`, `rasterize_batch_accumulated`, `release` |
| **Event** | None |
| **Error** | Render failure → backend released, original error kept |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| One SceneFrame with overlay planes | The frame is rasterized | The framebuffer clears transparent and overlay alpha is preserved |
| GPU render fails mid-frame | Rasterization raises | GL resources are released and the original error is preserved |
| A shutter group of three scene frames with weights | Rasterize accumulated | One accumulated RGBA frame is returned, not three |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Leaked GL resources after rasterization failure | 0 |

---

### FR-RENDERER-004: Video encoder capability

**Description:** The Video Encoder capability streams raw RGBA frames into FFmpeg and finalizes exactly one MP4 per recording session.

#### Business Logic

- FFmpeg receives raw frames in monotonically increasing order.
- Encoding finalizes exactly once per session.
- Encoder cancellation kills the subprocess and removes any partial output file.
- FFmpeg absence fails fast at recording start.

#### Edge Cases

- Cancellation is requested mid-run → subprocess killed, partial output removed.
- FFmpeg is not on PATH → fail fast at recording start, before any frame is piped.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | Recording parameters plus raw RGBA frame bytes |
| **Output** | Finalized MP4 video file |
| **Protocol** | `IVideoEncoderProtocol` |
| **Method** | `start_recording`, `add_frame`, `save`, `cancel`, `get_progress`, `frame_count` |
| **Event** | None |
| **Error** | FFmpeg not on PATH → fail fast at recording start |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FFmpeg is absent from PATH | Recording is started | Failure occurs at recording start, before any frame is piped |
| Cancellation is requested mid-run | The encoder runs | The subprocess is killed and the partial MP4 is removed |
| Ten frames are piped in monotonic order | Encoding runs | Exactly one MP4 is finalized containing ten frames |

#### Metric

| Target Metric | Value |
|---------------|-------|
| MP4 finalization success rate per session | 100% |
| Cancelled runs leaving a partial output file | 0 |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `RendererOrchestrator` |
| Aggregate | `RendererAggregate` |
| Method | `execute` |
| Request | `RendererRequestVO` |
| Response | `RendererResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
