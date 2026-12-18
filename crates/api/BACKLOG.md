# BACKLOG — API

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-12-13

## Progress Overview

State: Done — DS-API-001..DS-API-010 ported to Rust (`crates/api`, `psd-api` binary) over Axum, Tower, Tower-HTTP, Utoipa, JSON Web Token, and Ring, delegating to `ISystemAggregate` and `ScriptingAggregate` through the API composition root.

## Backlog Status

### DS-API-001: Transport envelope and error taxonomy

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Unified error envelope, `ApiErrorCode`, status mapping, and fallback/unexpected error handling implemented in the response view and API controller. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-002: Health and config

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /api/health` and `GET /api/config` implemented with typed `HealthResponse` and `ConfigResponse` schemas. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-003: Inspect input

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `POST /api/inspect` validates `.psd` suffix, parent traversal, and file existence, then delegates `ValidatePsd`, `ParsePsd`, and `ClassifyLayers` to `ScriptingAggregate`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-004: Render lifecycle — start, progress, result, view

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `POST /api/renders`, `GET /api/renders`, `GET /api/renders/{run_id}`, `GET /api/renders/{run_id}/progress`, and `GET /api/renders/{run_id}/view` implemented with output-path confinement. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-005: Events stream

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /api/renders/{run_id}/events` streams SSE `state`, `progress`, and `terminal` frames with pre-stream 404/400 validation. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-006: Cancel and retry

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `POST /api/renders/{run_id}/cancel` and `POST /api/renders/{run_id}/retry` wired to `ISystemAggregate`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-007: Output retrieval

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /api/renders/{run_id}/output/meta` and `GET /api/renders/{run_id}/output` implemented with 409/404 availability semantics. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-008: Request correlation, CORS, and profile enforcement

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `X-Request-ID` correlation middleware, loopback + explicit CORS policy, and loopback/hosted bind enforcement in `psd-api` entrypoint. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-009: OpenAPI contract

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /openapi.json` served via `utoipa` with typed schemas for all JSON routes and error responses. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DS-API-010: Auth login, upload, and account guard

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `POST /api/auth/login`, `POST /api/upload` (bounded 500 MiB multipart PSD upload with `8BPS` magic check), and `authorize_mutating_request` bearer/CSRF/origin guard. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Product scope and goals | [PRD.md](../../PRD.md) |
| ROADMAP.md | Priority phasing | [ROADMAP.md](../../ROADMAP.md) |
| DESIGN.md | API transport design | [DESIGN.md](DESIGN.md) |
| ARCHITECTURE.md | Layer boundaries | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

