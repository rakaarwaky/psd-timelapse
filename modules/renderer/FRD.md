# FRD — PSD Timelapse Renderer

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## System Overview

The PSD Timelapse Renderer consumes the Compositor's immutable `Iterator[SceneFrame]` stream and produces one deterministic 9:16 H.264 MP4. The renderer is controlled by one Agent Renderer Orchestrator. One render run processes exactly one video sequentially; it rasterizes each projected scene frame into raw RGBA pixels and streams them into FFmpeg in monotonic frame order.

The renderer is compute-agnostic: it runs on a headless surfaceless EGL/PyOpenGL GPU context when available and falls back to an equivalent Pillow-based CPU software rasterizer without hardcoded device assumptions. Texture memory is managed behind one surface cache regardless of backend.

```text
Iterator[SceneFrame] (from Compositor)
     |
     v
Agent Renderer Orchestrator
     |
     v
Render Context & Driver
     |
     v
Texture & Surface Manager
     |
     v
Frame Rasterizer
     |
     v
Video Encoder (sequential FFmpeg pipe)
     |
     v
One MP4
```

The four capabilities are the only feature owners in the renderer. The orchestrator owns coordination, progress reporting, cancellation boundaries, and dependency order; it does not duplicate capability responsibilities.

## Functional Requirements

### FR-001: Render Context & Driver Capability

- **Description**: The Render Context capability initializes and manages the graphics compute context (headless surfaceless EGL/PyOpenGL on GPU, Pillow CPU software fallback) and owns shader compilation state.
- **Input**: Render device configuration (preferred backend, output dimensions) probed at wiring time.
- **Output**: An active `RenderSessionVO` describing the resolved backend kind and session state, plus driver lifecycle operations.
- **Business Rules**: GPU initialization failure must degrade gracefully to the CPU software backend without user intervention. A session is bound to one output size; a size change reinitializes the underlying context deterministically. Per-session GL objects must be released when the context closes. The clear color of every framebuffer is transparent `(0, 0, 0, 0)`.
- **Edge Cases**: Environments without OpenGL drivers (headless CI) always resolve to the CPU backend. Repeated acquisition with identical configuration reuses the live session.
- **Error Handling**: Shader compilation failure, invalid framebuffer, or unsupported context creation produces a capability-owned rendering error and triggers CPU fallback where possible.

### FR-002: Texture & Surface Manager Capability

- **Description**: The Surface Manager capability resolves layer textures into uploadable RGBA images and manages their caching in GPU VRAM or CPU RAM with LRU eviction.
- **Input**: `SceneLayer` value objects carrying inline image data, texture paths, optional masks, and opacity values.
- **Output**: Bound surface handles (`SurfaceHandleVO`) and resolved RGBA images ready for upload or direct sampling.
- **Business Rules**: Inline image data takes precedence over texture paths. Mask compositing scales the base alpha channel; opacity multiplies it. Cache entries are deduplicated per layer identity and evicted least-recently-used beyond the configured limit. Rasterization never resolves invisible planes; the rasterizer skips them before resolution so no surface is allocated for an invisible layer.
- **Edge Cases**: A missing texture file resolves to a transparent 1×1 pixel placeholder rather than failing the whole frame. A transparent texture is valid and must remain transparent.
- **Error Handling**: Undecodable image data, invalid cache limits, or non-finite opacity values produce a capability-owned surface error.

### FR-003: Frame Rasterizer Capability

- **Description**: The Frame Rasterizer capability executes quad drawing for one complete `SceneFrame`, binds MVP matrices, applies alpha blending, and reads back raw pixel bytes.
- **Input**: One immutable `SceneFrame`, the active render session, and bound surfaces from the Surface Manager.
- **Output**: One `FrameBufferBytesVO` containing raw RGBA bytes at the exact configured output dimensions.
- **Business Rules**: Planes are drawn in declared z-order with depth testing and `SRC_ALPHA / ONE_MINUS_SRC_ALPHA` blending. UV orientation must survive readback (bottom-up GL buffers are flipped to top-down). The rasterizer performs no clipping. Design planes reach it already masked to the mockup silhouette by the Compositor's Design Mockup capability, so the base, Photoshop UI, canvas, cursor, and brush planes carry no clip input and cannot be clipped here. Per-frame resources must be released deterministically after readback.
- **Edge Cases**: A plane marked invisible is skipped without changing other plane depth. Readback preserves the expected RGBA channel order and exact output size. Identical frames produce byte-identical rasters.
- **Error Handling**: Invalid SceneFrame geometry, failed readback, or an inactive render session produces a capability-owned rasterization error.

### FR-004: Video Encoder Capability

- **Description**: The Video Encoder capability manages the FFmpeg subprocess stdin stream, monitors H.264 compression progress, and finalizes the MP4 container.
- **Input**: One encoding request (output path, size, FPS, codec, CRF/preset, target frame count, aspect ratio), raw RGBA frames in sequential order, and a progress callback.
- **Output**: One `RenderResultVO` reporting the finalized video path, encoded frame count, and fps.
- **Business Rules**: Frames are written as rawvideo RGBA on stdin in monotonically increasing order. Codec resolution probes available hardware/software encoders and prefers the requested codec. Output dimensions are normalized to even integers for macroblock alignment. The moov atom is moved to the file head when the codec supports faststart. Cancellation kills the subprocess and removes partial output.
- **Edge Cases**: A zero-frame stream travels the normal finalize path and surfaces as a loud failure — never a silent success or an empty artifact. FFmpeg absence raises a capability-owned encoder error at start instead of mid-stream. A frame stream that yields fewer frames than `total_frames` fails loudly with a renderer error naming both counts; the renderer never finalizes a short output as success.
- **Input Validation**: `render_video` rejects `total_frames <= 0` and `fps < 1` with a renderer error before the encoder subprocess spawns.
- **Error Handling**: Non-zero FFmpeg exit codes surface stderr content in the error; stdin write failures include collected stderr context; timeouts kill the process after the configured deadline.

## API Contract

Aggregate operations (consumed by the System controller):

| Operation      | Owner                     | Input                                                          | Output             | Description                                                        |
| -------------- | ------------------------- | -------------------------------------------------------------- | ------------------ | ------------------------------------------------------------------ |
| `render_video` | `RendererOrchestrator`    | `Iterator[SceneFrame]`, total frames, fps, output path, config, callback | `RenderResultVO` | Rasterize and encode the scene stream into one MP4 sequentially.   |
| `cancel`       | `RendererOrchestrator`    | —                                                              | —                  | Request cancellation at the next safe sequential frame boundary.   |

Capability operations (real implementations):

| Operation          | Owner                              | Input                                   | Output                            | Description                                          |
| ------------------ | ---------------------------------- | --------------------------------------- | --------------------------------- | ---------------------------------------------------- |
| `acquire_session`  | `CapabilitiesRenderContext`        | Render device config                    | `RenderSessionVO`                 | Resolve backend and bind one compute context.         |
| `resolve_layer_image` | `CapabilitiesSurfaceManager` | SceneLayer                              | Resolved RGBA image               | Resolve inline/path/mask/opacity into pixels.         |
| `surface_handle`   | `CapabilitiesSurfaceManager`       | SceneLayer                              | `SurfaceHandleVO`                   | Report the cached surface identity for one layer.     |
| `rasterize`        | `CapabilitiesFrameRasterizer`      | SceneFrame                              | `FrameBufferBytesVO`              | Draw all planes and read back raw RGBA bytes.         |
| `start_recording` / `add_frame` / `save` | `CapabilitiesVideoEncoder` | Encoding request + raw frame bytes | `RenderResultVO`            | Stream frames into FFmpeg and finalize the MP4.       |

## Integration Points

- **3rd Party**: PyOpenGL drives the persistent headless (surfaceless) EGL GPU rendering context and pipeline; it ships as the renderer's optional `gpu` extra. Pillow supplies the CPU software rasterizer fallback and decodes textures. NumPy supplies matrix math. FFmpeg encodes the ordered raw frames into one MP4.
- **Internal**: The Agent Renderer Orchestrator consumes the Compositor's `Iterator[SceneFrame]` stream through the shared `RendererAggregate` contract. Shared taxonomy provides SceneFrame, SceneLayer, CameraState VOs and renderer-specific value objects. The System controller orchestrates Compositor then Renderer; the Renderer depends on shared only, never on sibling modules.

## Non-functional Requirements (Detailed)

- **Performance**: Streaming is O(1) in memory with respect to total frame count; RAM consumption stays flat during long renders because frames are processed one at a time.
- **Determinism**: Identical scene streams and encoding configuration produce byte-identical output videos on the CPU software backend (the pinned PR-gate condition). On the GPU backend, byte equality depends on the driver and Mesa build and is not a reproducible CI claim.
- **Cancellation latency**: Bounded by the slowest single frame — one rasterize plus one FFmpeg stdin write. Cancellation is observed at the next safe sequential frame boundary, not mid-frame. A multi-second GPU readback or a stalled FFmpeg stdin pipe can delay cancel response by one frame.
- **Portability**: The renderer is headless-CI compatible and automatically selects the CPU software rasterizer when GPU drivers are unavailable.
- **Maintainability**: Each of the four capabilities has one owner, one implementation boundary, and one contract protocol. No capability may duplicate another capability's responsibility.
- **Resource safety**: FFmpeg subprocesses are cleanly terminated and temporary resources removed on completion, failure, or cancellation signals.

## Test Scenarios

Verification state for these scenarios lives in [BACKLOG.md](BACKLOG.md).

- GPU-unavailable environments resolve to the CPU software rasterizer automatically.
- The framebuffer clears transparent `(0, 0, 0, 0)` and preserves alpha on overlay planes.
- Design-only clipping never clips base, UI, canvas, cursor, or brush planes.
- GL resource release is deterministic on the live EGL/PyOpenGL path when a render fails.
- FFmpeg receives raw frames in monotonically increasing order and finalizes exactly once.
- Encoder cancellation kills the subprocess and removes the partial output file.
- Identical input streams produce identical MP4 outputs across runs.
- Memory stays flat across a multi-thousand-frame streaming render.

## Assumptions & Constraints

- The Renderer consumes exactly one `Iterator[SceneFrame]` stream per run and never reads PSD files or manifests directly.
- The default output is 1080×1920 at 30 FPS, CRF 18, yuv420p, H.264.
- FFmpeg is assumed present on PATH; its absence fails fast at recording start.
- GPU availability is probed at container wiring time and may differ per environment without changing contracts.
- `PSD_RASTER_BACKEND=cpu` forces the CPU software rasterizer and skips GPU probing entirely; it is the setting the PR gate pins.

## Glossary

- **Render session**: One bound compute context (backend + output size) shared by rasterization passes.
- **Surface handle**: One cached texture identity managed by the Surface Manager.
- **Rasterize**: Project and draw all scene planes of one `SceneFrame` into raw RGBA bytes.
- **Encoding request**: The parameter bundle describing one sequential FFmpeg recording session.
- **Backend kind**: The resolved compute device class (`GPU` or `CPU`) for one render session.

## Reference

- [Project PRD](../../PRD.md)
- [Compositor FRD](../compositor/FRD.md)
- [Shared FRD](../shared/FRD.md)
- [Scripting FRD](../scripting/FRD.md)
- [Animator FRD](../animator/FRD.md)
- [System FRD](../system/FRD.md)
