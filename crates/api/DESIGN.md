# DESIGN — Web API Transport

## Design Overview

The Web API Transport surface is the local HTTP boundary for PSD Timelapse. It exposes the System and Scripting aggregates as a typed Axum application that a dashboard polls or streams: health and config at the top, one inspect operation for input validation, multipart PSD upload, the render lifecycle (start, progress, result, view, events, cancel, retry), and output retrieval. Every JSON route is declared with typed request and response schemas and its failure statuses, so `GET /openapi.json` is the machine-readable promise the dashboard consumes. The surface owns only transport concerns — request validation, output-path confinement, CORS, request correlation, opt-in bearer/CSRF auth, and the unified error envelope `{"error": {"code", "message", "stage"}}`; pipeline behavior lives in the aggregates it delegates to. The local profile binds loopback by default, and hosting is an explicit operator decision rather than a silent default.

## Design Requirements

### DS-API-001: Transport envelope and error taxonomy

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Error envelope | Every failure across all routes | `envelope.error` | `{"error": {"code": str, "message": str, "stage": str \| null}}`; emitted by `surface_api_response_view::error_envelope` |
| ApiErrorCode | Transport-level codes the System taxonomy does not own | `error.code` | `REQUEST_INVALID`, `RUN_NOT_FOUND`, `CONTROLLER_ERROR` |
| Status mapping | How a controller code becomes HTTP | `status.for-code` | `ACTIVE_JOB_CONFLICT`→409, `INPUT_MISSING`/`INPUT_UNSUPPORTED`/`CONFIG_INVALID`/`VALIDATION_FAILED`→400, `OUTPUT_UNAVAILABLE`→409, otherwise 500 |
| Framework failures | Router-generated 4xx/5xx without an `ApiTransportError` | `envelope.framework` | `error_envelope_for_status`: 404→`RUN_NOT_FOUND`, other 4xx→`REQUEST_INVALID`, 5xx→`CONTROLLER_ERROR` |
| Unmapped failure | Any unhandled exception | `envelope.unexpected` | `CONTROLLER_ERROR` envelope; raw text only on loopback, otherwise `Internal error {request_id}` (hosted profile) |
| Pipeline stage | Stage the failure was raised in | `envelope.stage` | `PipelineStage` string when known, `null` otherwise |

### DS-API-002: Health and config

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `GET /api/health` | Service liveness plus controller state | `route.health` | `{"status": "ok", "state": <PipelineStage>}` |
| `GET /api/config` | Validated local System configuration | `route.config` | `width`, `height`, `fps`, `codec`, `crf`, `preset`, `pixel_format`, `output_dir`, `workspace_dir`, `cleanup_on_failure` |
| Typed responses | Contract declaration | `response.model` | `HealthResponse`, `ConfigResponse` in the schema view |

### DS-API-003: Inspect input

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `POST /api/inspect` | Validate one local PSD without starting a render | `route.inspect` | Body `{input_path: str}`; delegates `ValidatePsd`, `ParsePsd`, `ClassifyLayers` to the Scripting aggregate |
| Success | PSD accepted | `inspect.ok` | `{valid, summary{has_layers,width,height,layer_count,top_level_count}, layer_count, layers[{name,classification,reveal_style,bounds,visible}]}` |
| Bad suffix | Input is not `.psd` | `inspect.bad-suffix` | 400, `INPUT_UNSUPPORTED`, stage `validating` |
| Missing file | Path does not exist | `inspect.missing` | 400, `INPUT_MISSING`, stage `validating` |
| Validation failure | Aggregate rejects the PSD | `inspect.rejected` | 400, `VALIDATION_FAILED`, stage `validating` |
| Local-trust assumption | Absolute paths outside managed roots are accepted | `inspect.trust` | The local profile binds loopback by default; `PSD_AUTH_TOKEN` is the mitigation in hosted mode. Absolute `.psd` paths the server user can read are accepted — no managed-root confinement for `inspect` |

### DS-API-004: Render lifecycle — start, progress, result

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `POST /api/renders` | Start one render and return its handle | `route.render.start` | Body `{input_path: str, output_path?: str}`; returns `RunHandleResponse{run_id, state, input_path}` |
| Output-path confinement | Validate `output_path` before dispatch | `render.confinement` | Reject non-`.mp4` and directory with 400 `REQUEST_INVALID`; accept only resolved paths under `output_dir` / `workspace_dir` / XDG data dir unless `PSD_TL_ALLOW_ANY_OUTPUT=1` |
| Active conflict | Controller already running | `render.conflict` | 409 `ACTIVE_JOB_CONFLICT` |
| `GET /api/renders/{run_id}/progress` | Poll one run's snapshot | `route.render.progress` | `ProgressResponse{run_id, stage, current, total, percent, message}` |
| `GET /api/renders/{run_id}` | Terminal evidence | `route.render.result` | `RunResultResponse` with paths, `total_frames`, `fps`, `error`; 404 when no terminal result exists |
| `GET /api/renders/{run_id}/view` | Single polled dashboard view | `route.render.view` | `{run_id, stage, progress, output_path (null until complete), error (null until stopped)}` |
| Malformed run id | Non-UUID path segment | `render.bad-id` | 400 `REQUEST_INVALID` |

### DS-API-005: Events stream

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `GET /api/renders/{run_id}/events` | Server-sent progress stream for one run | `route.events` | `text/event-stream`, `Cache-Control: no-cache`, `X-Accel-Buffering: no` |
| Opening frame | Stream opens with current state | `events.opening` | `event: state` carrying `{run_id, state, stage}`; terminal result wins over an in-flight snapshot |
| Progress frames | Monotonic updates | `events.progress` | `event: progress` emitted only when the payload changes; `retry: 150` reconnect hint |
| Terminal frame | Run reached `completed` / `failed` / `cancelled` | `events.terminal` | `event: terminal` carrying `RunResultResponse`; stream closes after it |
| Pre-stream 404 | Unknown run at open | `events.unknown` | 404 `RUN_NOT_FOUND` before any frame is emitted |

### DS-API-006: Cancel and retry

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `POST /api/renders/{run_id}/cancel` | Request cancellation | `route.cancel` | Returns `{cancelled: bool}`; `CANCELED_BY_CALLER` is the exact FRD §8 code string |
| `POST /api/renders/{run_id}/retry` | Retry a terminal run | `route.retry` | Returns `RunHandleResponse` for the new run; 409 when the controller is busy |
| Errors | Cancel/retry on unknown run | `route.cancel.errors` | 404 `RUN_NOT_FOUND` |

### DS-API-007: Output retrieval

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `GET /api/renders/{run_id}/output/meta` | Download availability | `route.output.meta` | `OutputMetaResponse{available, video_path, size_bytes, state}`; 200 always reports availability (`available` false for not-yet-complete) |
| `GET /api/renders/{run_id}/output` | Stream the MP4 | `route.output.download` | `video/mp4` response with attachment disposition; 409 `OUTPUT_UNAVAILABLE` for non-completed runs; 404 for unknown run or deleted file |
| Honest availability | Only real paths are returned | `output.honest` | `video_path` is `null` unless the run is complete; the response never invents a download URL |

### DS-API-008: Request correlation and CORS

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Correlation header | Tie app log, evidence, and error envelope to one call | `request.id` | `X-Request-ID` from caller or generated; bound by `request_id_middleware` in `surface_api_request_controller`, echoed on the response |
| CORS allow-list | Loopback origins by default | `cors.loopback` | `LOOPBACK_ORIGIN_REGEX` matches `localhost`, `127/8`, `[::1]` on any port |
| CORS extras | `PSD_API_CORS_ORIGINS` env var | `cors.extras` | Comma-separated origins appended to the loopback set; a `*` entry is dropped, never installed as a wildcard |
| Methods | Allowed verbs | `cors.methods` | `GET`, `POST`, `OPTIONS` |

### DS-API-009: OpenAPI contract

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Published document | Machine-readable promise | `openapi.endpoint` | `GET /openapi.json` serves the typed OpenAPI document; title `PSD Timelapse API` |
| Typed responses | No untyped 200 | `openapi.typed` | Every JSON success route declares a typed response schema; download routes declare `video/mp4`, events declare `text/event-stream` |
| Failure statuses | Documented per route | `openapi.failures` | `400`, `404`, `409`, `500` map each status to the `ErrorResponse` schema |

### DS-API-010: Auth login and account guard

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `POST /api/auth/login` | Validate local credentials and mint a bearer token | `route.auth.login` | Body `{username: str, password: str}`; returns 401 when credentials are wrong, 400 when login is unconfigured |
| Account storage | Credential records under XDG config | `auth.account-store` | PBKDF2-hashed credentials managed via the shared account utility |
| Mutating guard | Bearer/CSRF + loopback origin check | `auth.authorize` | `authorize_mutating_request` rejects mutating routes without a valid token; cross-origin callers are refused even with a token |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
