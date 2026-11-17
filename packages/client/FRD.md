# FRD — Client Capabilities

**Audience:** Engineers implementing the HTTP transport, domain capabilities, and SSE streaming for the PSD Timelapse web UI client.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this package follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Feature Overview

The client capabilities layer owns the concrete HTTP transport, domain-specific capabilities, and SSE streaming that the web UI surfaces consume. Each capability implements one subsystem protocol from the shared contract layer and delegates wire serialization to shared utilities. The aggregate facade (`IClientAggregate`) composes all capabilities into one dependency the DI container wires once.

## Functional Requirements

### FR-CLIENT-001: HTTP Transport & Error Envelope Handling

**Description:** Low-level HTTP transport wraps global `fetch` with base URL, default headers, abort signal handling, JSON decoding, and error envelope normalization.

#### Business Logic

- Wraps global `fetch` with base URL concatenation and default headers (`Content-Type: application/json`, `Accept: application/json`).
- Composes caller's `AbortSignal` with `AbortSignal.timeout(TIMEOUT_DEFAULT_MS)` via `AbortSignal.any()`.
- Parses JSON responses for 2xx status codes.
- Catches 4xx/5xx and delegates to `normalizeErrorEnvelope(status, json)` from the shared parser utility.
- Network failures (fetch rejects) produce `NetworkConnectionError`.
- Timeout aborts produce `NetworkConnectionError` with timeout context.

#### Edge Cases

- Non-JSON error body → `normalizeErrorEnvelope` falls back to `HTTP_{status}` code.
- Timeout race between caller signal and default timeout → first abort wins.
- POST without body → sends request without body payload.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IClientTransportProtocol` |
| Method | `get<T>(path, signal?)`, `post<T, B>(path, body?, signal?)` |
| Input | Route path, optional body, optional AbortSignal |
| Output | Parsed JSON response of type `T` |
| Error | `ApiTransportError` (4xx/5xx), `NetworkConnectionError` (network/timeout) |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-CLIENT-001 | GET /health with mock 200 | Returns parsed JSON body |
| FR-CLIENT-001 | POST /inspect with 400 | Throws ApiTransportError with retryable=false |
| FR-CLIENT-001 | GET with network failure | Throws NetworkConnectionError with retryable=true |
| FR-CLIENT-001 | GET with timeout | Throws NetworkConnectionError with timeout message |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Retryable status codes | 408, 425, 429, 5xx → true; 400, 404, 422 → false; 409 → conditional |

### FR-CLIENT-002: PSD Document Inspection

**Description:** Validates input path and dispatches PSD inspection to the API, mapping wire response to domain VO.

#### Business Logic

- Validates `input_path` is a non-empty string before dispatch.
- POSTs `InspectInputRequest` to `/inspect` via transport.
- Returns `InspectResponsePayload` with layers mapped to include `LayerBoundsVO` passthrough.

#### Edge Cases

- Empty or whitespace-only input_path → throws `ClientError` before network call.
- Server returns empty layers array → valid response with `layer_count: 0`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IClientInspectProtocol` |
| Method | `inspectPsd(request, signal?)` |
| Input | `InspectInputRequest` with `input_path` |
| Output | `InspectResponsePayload` |
| Error | `ClientError` for invalid input; transport errors propagate |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-CLIENT-002 | inspectPsd with valid path | Delegates to transport POST /inspect |
| FR-CLIENT-002 | inspectPsd with empty path | Throws ClientError without network call |
| FR-CLIENT-002 | Response with bounds | LayerBoundsVO x,y,width,height unchanged |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Input validation | Non-empty string required |

### FR-CLIENT-003: Render Job Lifecycle Management

**Description:** Manages the full render lifecycle: start, progress polling, result retrieval, view querying, output metadata, cancellation, and retry.

#### Business Logic

- `startRender`: POSTs `StartRenderRequest` to `/renders`.
- `getProgress`: GETs `/renders/:run_id/progress`.
- `getResult`: GETs `/renders/:run_id`.
- `getView`: GETs `/renders/:run_id/view`.
- `getOutputMeta`: GETs `/renders/:run_id/output/meta`.
- `cancelRender`: POSTs to `/renders/:run_id/cancel`.
- `retryRender`: POSTs to `/renders/:run_id/retry`.

#### Edge Cases

- Cancel on already-completed run → server returns `{ cancelled: false }`.
- Retry on active run → server returns 409 conflict.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IClientRenderProtocol` |
| Method | `startRender`, `getProgress`, `getResult`, `getView`, `getOutputMeta`, `cancelRender`, `retryRender` |
| Input | `StartRenderRequest` or `runId: string` |
| Output | Corresponding response payloads |
| Error | Transport errors propagate |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-CLIENT-003 | startRender | POSTs to /renders with request body |
| FR-CLIENT-003 | getProgress | GETs /renders/:run_id/progress |
| FR-CLIENT-003 | cancelRender | POSTs to /renders/:run_id/cancel |
| FR-CLIENT-003 | retryRender | POSTs to /renders/:run_id/retry |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Lifecycle methods | 7 |

### FR-CLIENT-004: Server-Sent Events Telemetry Streaming

**Description:** SSE streaming subscribes to render job events using chunked fetch with ReadableStream reader, parsing SSE frames and dispatching to typed callbacks.

#### Business Logic

- Uses chunked `fetch` with `ReadableStream` reader (NOT EventSource) against `/api/renders/:run_id/events`.
- Owns its own fetch/AbortController (does NOT reuse `IClientTransportProtocol`).
- Sets `Accept: text/event-stream` header.
- Parses SSE frames via `parseSseChunk`: `retry:` opening frame, then `id:`/`event:`/`data:` frames.
- Dispatches: `state` → onState, `progress` → onProgress, `terminal` → onTerminal (then closes).
- Returns unsubscribe function that aborts the underlying fetch.

#### Edge Cases

- Non-2xx before streaming starts → invokes `onError` with `ApiTransportError` via `normalizeErrorEnvelope`.
- Stream closes without terminal event → invokes `onError` with `ServerStreamError`.
- Does NOT apply `TIMEOUT_DEFAULT_MS` (long-lived stream, honors only caller abort).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IClientStreamProtocol` |
| Method | `subscribeEvents(runId, onState, onProgress, onTerminal, onError)` |
| Input | Run ID, four callback functions |
| Output | Unsubscribe `() => void` |
| Error | `ApiTransportError` (non-2xx), `ServerStreamError` (unexpected close) |
| Event | `state`, `progress`, `terminal` SSE event types |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-CLIENT-004 | SSE progress event | onProgress callback invoked with parsed data |
| FR-CLIENT-004 | SSE terminal event | onTerminal invoked, stream closed |
| FR-CLIENT-004 | 404 before stream | onError with ApiTransportError |
| FR-CLIENT-004 | Stream close without terminal | onError with ServerStreamError |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Event types dispatched | 3 (state, progress, terminal) |

### FR-CLIENT-005: System Health & Configuration Diagnostics

**Description:** System health and configuration probes delegate to transport GET calls for `/health` and `/config`.

#### Business Logic

- `getHealth`: GETs `/health` via transport, returns `HealthResponsePayload`.
- `getConfig`: GETs `/config` via transport, returns `ConfigResponsePayload`.

#### Edge Cases

- Degraded service → `status` field reflects actual state (e.g., "degraded").
- Server unreachable → transport-level `NetworkConnectionError`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IClientSystemProtocol` |
| Method | `getHealth(signal?)`, `getConfig(signal?)` |
| Input | Optional AbortSignal |
| Output | `HealthResponsePayload`, `ConfigResponsePayload` |
| Error | Transport errors propagate |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-CLIENT-005 | getHealth | Returns HealthResponsePayload with status and state |
| FR-CLIENT-005 | getConfig | Returns ConfigResponsePayload with all fields |
| FR-CLIENT-005 | Degraded service | status field is "degraded", not "ok" |

#### Metric

| Target Metric | Value |
|---------------|-------|
| System endpoints | 2 (/health, /config) |

### FR-CLIENT-006: Orchestration & Composition Root

**Description:** The aggregate facade composes all subsystem protocol implementations into one `IClientAggregate` dependency, mapping wire payloads to domain VOs consumed by surfaces.

#### Business Logic

- `inspect` maps `InspectResponsePayload` → `PsdDocumentInfoVO`.
- `startRender` maps `RunHandleResponsePayload` → `RenderExecutionHandle`.
- `checkProgress` maps `ProgressResponsePayload` → `ProgressSnapshotVO`.
- `fetchResult` maps `OutputMetaResponsePayload` → `RenderOutputMetaVO`.
- `cancel` maps `CancelResponsePayload.cancelled` → `boolean`.
- `retry` maps `RunHandleResponsePayload` → `RenderExecutionHandle`.
- `watchProgress` composes stream subscription with VO mapping callbacks.
- `probeHealth` maps `HealthResponsePayload` → `SystemHealthVO`.
- `loadConfig` maps `ConfigResponsePayload` → `SystemConfigVO`.

#### Edge Cases

- Any subsystem error propagates to aggregate caller without masking.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IClientAggregate` |
| Method | `inspect`, `startRender`, `checkProgress`, `fetchResult`, `cancel`, `retry`, `watchProgress`, `probeHealth`, `loadConfig` |
| Input | Domain-typed inputs |
| Output | Domain VOs |
| Error | Subsystem errors propagate |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-CLIENT-006 | End-to-end | All aggregate methods delegate correctly |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Aggregate methods | 9 |

## Public Interface

### Protocol API

| Protocol | Method | Seam Responsibility |
|----------|--------|---------------------|
| `IClientTransportProtocol` | `get`, `post` | HTTP transport with error normalization and timeout composition |
| `IClientInspectProtocol` | `inspectPsd` | PSD input path validation and layer inspection dispatch |
| `IClientRenderProtocol` | `startRender`, `getProgress`, `getResult`, `getView`, `getOutputMeta`, `cancelRender`, `retryRender` | Render execution lifecycle, progress polling, and cancellation |
| `IClientStreamProtocol` | `subscribeEvents` | Server-Sent Events telemetry streaming and callback dispatch |
| `IClientSystemProtocol` | `getHealth`, `getConfig` | System health check and configuration retrieval |

### Aggregate API

| Aggregate | Method | Delegates To |
|-----------|--------|--------------|
| `IClientAggregate` | `inspect` | `IClientInspectProtocol` |
| `IClientAggregate` | `startRender` | `IClientRenderProtocol` |
| `IClientAggregate` | `checkProgress` | `IClientRenderProtocol` |
| `IClientAggregate` | `fetchResult` | `IClientRenderProtocol` |
| `IClientAggregate` | `cancel` | `IClientRenderProtocol` |
| `IClientAggregate` | `retry` | `IClientRenderProtocol` |
| `IClientAggregate` | `watchProgress` | `IClientStreamProtocol` |
| `IClientAggregate` | `probeHealth` | `IClientSystemProtocol` |
| `IClientAggregate` | `loadConfig` | `IClientSystemProtocol` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
