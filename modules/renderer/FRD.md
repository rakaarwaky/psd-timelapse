# FRD — PSD Timelapse Renderer

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The PSD Timelapse Renderer consumes the Compositor's immutable `Iterator[SceneFrame]` stream and produces one deterministic 9:16 H.264 MP4. The renderer is controlled by one Agent Renderer Orchestrator. One render run processes exactly one video sequentially; it rasterizes each projected scene frame into raw RGBA pixels and streams them into FFmpeg in monotonic frame order.

The renderer is compute-agnostic: it runs on a headless surfaceless EGL/PyOpenGL GPU context when available and falls back to an equivalent Pillow-based CPU software rasterizer without hardcoded device assumptions. Texture memory is managed behind one surface cache regardless of backend.

## Functional Requirements

### FR-RENDERER-001: Render context and driver capability

**Description:** The Render Context capability initializes and manages the graphics compute context (headless surfaceless EGL/PyOpenGL on GPU, Pillow CPU software fallback) and owns shader compilation state.

#### Business Logic

- GPU context is created at container wiring time; failure degrades to the CPU software rasterizer.
- Shader compilation state is owned by the Render Context capability, not the Rasterizer.
- `PSD_RASTER_BACKEND=cpu` forces the CPU software rasterizer and skips GPU probing entirely.

#### Edge Cases

- GPU unavailable → automatic fallback to CPU software rasterizer.
- Context creation fails → degrade to CPU without changing contracts.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Render Context capability initializes and manages the graphics compute context (headless surfaceless EGL/PyOpenGL on GPU, Pillow CPU software fallback) and owns shader compilation state. |
| Business Rules | GPU context is created at container wiring time; failure degrades to the CPU software rasterizer. Shader compilation state is owned by the Render Context capability, not the Rasterizer. `PSD_RASTER_BACKEND=cpu` forces the CPU software rasterizer and skips GPU probing entirely. |
| Edge Cases | GPU unavailable → automatic fallback to CPU software rasterizer. Context creation fails → degrade to CPU without changing contracts. |
| Capability | RenderContextCapability |
| Protocol | `IRendererProtocol` |
| Method | `execute` |
| Input | Render device config |
| Output | Bound compute context (GPU or CPU backend kind) |
| Error | Context creation failure → CPU fallback |
| Event | None |
| Test | `PSD_RASTER_BACKEND=cpu` skips GPU probe entirely during container wiring; GPU probe raising AttributeError degrades to CPU software rasterizer |
| Metric | None |

### FR-RENDERER-002: Texture and surface manager capability

**Description:** The Texture and Surface Manager capability resolves one cached surface identity per scene layer, owns the surface cache, and reports texture identity through `surface_handle`.

#### Business Logic

- One surface cache regardless of backend (GPU texture or CPU Pillow image).
- Surface handle is the cached texture identity managed by the Surface Manager.
- Memory is bounded by entries and bytes (128 MiB ceiling).

#### Edge Cases

- Decompression bomb → degrade to blank, not cached.
- Cache eviction → LRU eviction under byte ceiling.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Texture and Surface Manager capability resolves one cached surface identity per scene layer, owns the surface cache, and reports texture identity through `surface_handle`. |
| Business Rules | One surface cache regardless of backend (GPU texture or CPU Pillow image). Surface handle is the cached texture identity managed by the Surface Manager. Memory is bounded by entries and bytes (128 MiB ceiling). |
| Edge Cases | Decompression bomb → degrade to blank, not cached. Cache eviction → LRU eviction under byte ceiling. |
| Capability | CapabilitiesSurfaceManager |
| Protocol | `IRendererProtocol` |
| Method | `execute` |
| Input | SceneLayer |
| Output | Resolved RGBA image / `SurfaceHandleVO` |
| Error | Decompression bomb → blank, not cached |
| Event | None |
| Test | Decompression bomb image degrades to blank, not cached; 2000 frames streamed keeps surface cache RSS growth bounded |
| Metric | None |

### FR-RENDERER-003: Frame rasterizer capability

**Description:** The Frame Rasterizer capability projects and draws all scene planes of one `SceneFrame` into raw RGBA bytes.

#### Business Logic

- The framebuffer clears transparent `(0, 0, 0, 0)` and preserves alpha on overlay planes.
- Design-only clipping never clips base, UI, canvas, cursor, or brush planes (design planes arrive pre-masked from the Compositor).
- GL resource release is deterministic on the live EGL/PyOpenGL path when a render fails.

#### Edge Cases

- Render fails mid-frame → backend released, error preserved.
- Non-design planes → source pixels unclipped, pixel-for-pixel.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Frame Rasterizer capability projects and draws all scene planes of one `SceneFrame` into raw RGBA bytes. |
| Business Rules | The framebuffer clears transparent `(0, 0, 0, 0)` and preserves alpha on overlay planes. Design-only clipping never clips base, UI, canvas, cursor, or brush planes (design planes arrive pre-masked from the Compositor). GL resource release is deterministic on the live EGL/PyOpenGL path when a render fails. |
| Edge Cases | Render fails mid-frame → backend released, error preserved. Non-design planes → source pixels unclipped, pixel-for-pixel. |
| Capability | CapabilitiesFrameRasterizer |
| Protocol | `IRendererProtocol` |
| Method | `execute` |
| Input | SceneFrame |
| Output | Raw RGBA bytes |
| Error | Render failure → backend released, original error kept |
| Event | None |
| Test | Overlay plane with alpha preserves alpha pixel-for-pixel; render fails on live EGL releases backend and keeps original error |
| Metric | None |

### FR-RENDERER-004: Video encoder capability

**Description:** The Video Encoder capability streams raw RGBA frames into FFmpeg and finalizes exactly one MP4 per recording session.

#### Business Logic

- FFmpeg receives raw frames in monotonically increasing order.
- Encoding finalizes exactly once per session.
- Encoder cancellation kills the subprocess and removes the partial output file.
- FFmpeg absence fails fast at recording start.

#### Edge Cases

- Cancel during run → subprocess killed, partial output removed.
- FFmpeg not on PATH → fail fast at recording start.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The Video Encoder capability streams raw RGBA frames into FFmpeg and finalizes exactly one MP4 per recording session. |
| Business Rules | FFmpeg receives raw frames in monotonically increasing order. Encoding finalizes exactly once per session. Encoder cancellation kills the subprocess and removes the partial output file. FFmpeg absence fails fast at recording start. |
| Edge Cases | Cancel during run → subprocess killed, partial output removed. FFmpeg not on PATH → fail fast at recording start. |
| Capability | CapabilitiesVideoEncoder |
| Protocol | `IRendererProtocol` |
| Method | `execute` |
| Input | Encoding request + raw RGBA frame bytes |
| Output | `EncodedFrameVO` / finalized MP4 |
| Error | FFmpeg not on PATH → fail fast at recording start |
| Event | None |
| Test | Cancel mid-encode kills subprocess and removes partial MP4; FFmpeg missing fails fast at recording start |
| Metric | None |

### FR-RENDERER-005: Rasterizer clipping (corrected)

**Description:** FR-RENDERER-003's description and business rules no longer credit the rasterizer with clipping; design-only clipping is compositor-side silhouette masking.

#### Business Logic

- `CompositedSceneVO.clip_bounds` and `SceneFrame.clip_bounds` are deleted along with their five constructor sites.
- Compositor FRD FR-RENDERER-005's `SceneFrame` output drops the clip-bounds term.
- Non-design planes (mockup/canvas) keep their source pixels unclipped.

#### Edge Cases

- Design planes arrive pre-masked to the mockup silhouette.
- Visual QA of pixel appearance stays Manual.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | FR-RENDERER-003's description and business rules no longer credit the rasterizer with clipping; design-only clipping is compositor-side silhouette masking. |
| Business Rules | `CompositedSceneVO.clip_bounds` and `SceneFrame.clip_bounds` are deleted along with their five constructor sites. Compositor FRD FR-RENDERER-005's `SceneFrame` output drops the clip-bounds term. Non-design planes (mockup/canvas) keep their source pixels unclipped. |
| Edge Cases | Design planes arrive pre-masked to the mockup silhouette. Visual QA of pixel appearance stays Manual. |
| Capability | CapabilitiesFrameRasterizer |
| Protocol | `IRendererProtocol` |
| Method | `execute` |
| Input | SceneFrame (clip bounds removed) |
| Output | Raw RGBA bytes with design planes pre-masked |
| Error | None |
| Event | None |
| Test | Design plane vs non-design plane: rasterize leaves non-design plane pixels unclipped |
| Metric | None |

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
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| DESIGN.md | UI and component layout | [DESIGN.md](DESIGN.md) |
