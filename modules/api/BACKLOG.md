# BACKLOG — API

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-11-17

## Progress Overview

Done: DS-API-001..DS-API-009 (local profile) shipped and green — `pytest modules/api -q` → 81 passed on this branch tip. The hosted-profile half of DS-API-008 (auth, tenancy, queue) is unbuilt and deferred as API-04.

## Backlog Status

### DS-API-001: Transport envelope and error taxonomy

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | One delegate-only controller (`surface_api_controller.py`) serves every operation; 81 tests green on this branch tip. Every route declares a `response_model` and its error statuses, and `GET /openapi.json` is the machine-readable promise (`unit_api_local_surface.py::test_openapi_json_is_served_with_the_documented_routes`, `::test_openapi_documents_a_typed_body_for_every_json_success`). `surface_api_response_view.py` owns the envelope, the `ApiErrorCode` enum, and the controller-code-to-HTTP mapping; `unit_api_envelope.py` pins the shape. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-002: Health and config

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /api/health` returns `{status, state}` and `GET /api/config` returns the locked output spec; both `HealthResponse` and `ConfigResponse` are typed in `surface_api_schema_view.py` and exercised by `unit_api_controller.py` and `unit_api_container.py`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-003: Inspect input

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `POST /api/inspect` delegates `VALIDATE_PSD`, `PARSE_PSD`, `CLASSIFY_LAYERS` to the Scripting aggregate without touching controller state; `tests/unit_api_inspect.py` is green inside the 81-test run and covers the suffix, missing-file, and validation-failure paths with their `VALIDATING` stage. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-004: Render lifecycle — start, progress, result

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | The start route is exercised by `unit_api_controller.py` inside the 81-test run; `unit_api_local_surface.py` adds the rejected directory, non-`.mp4`, escaping-symlink, and 409-not-400 answers for its `output_path`. `GET /api/renders/{run_id}` returns terminal evidence and 404 when none exists; `GET /api/renders/{run_id}/progress` returns the monotonic snapshot; `GET /api/renders/{run_id}/view` adds one polled view returning `run_id`, `stage`, `progress`, `output_path` (null until a completed artifact exists) and `error` (null until the run stopped with one); four tests in `unit_api_local_surface.py` pin those five fields and the 400/404 answers. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-005: Events stream

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /api/renders/{run_id}/events` opens one `text/event-stream` per run and carries `state`, `progress`, `terminal` frames from the controller to the dashboard; the stream reads `get_progress` and `get_run_result` rather than reaching into worker internals, so the stream and `/view` never disagree (`unit_api_events.py`). Owner decision 2026-09-15 (API-01): progress travels server-to-client only; start/cancel/config are already `POST`/`GET` routes. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-006: Cancel and retry

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `POST /api/renders/{run_id}/cancel` and `POST /api/renders/{run_id}/retry` are green; `CANCELED_BY_CALLER` is the exact FRD §8 code string and the retry handle comes back as `RunHandleResponse` with a 409 when the controller is busy. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-007: Output retrieval

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/unit_api_output.py` green; `/output/meta` and the download route are asserted against `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI. Status semantics are now explicit and typed: `200` on `/output/meta` always reports availability, `409` on `/output` means the run ended without an artifact (FAILED/CANCELLED), `404` means unknown run or a completed file that has since been deleted, and the download answers `FileResponse` with `video/mp4`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-008: Request correlation, CORS, and profile enforcement

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | The local-profile rules are enforced — P1/P2 needs no JWT, accounts, or cloud credentials. Hardened at `0db31fc` and asserted in `unit_api_local_surface.py`: `allow_origins` no longer carries `"*"` (loopback matches `LOOPBACK_ORIGIN_REGEX` for `localhost`, `127/8` and `[::1]` on any port, `PSD_API_CORS_ORIGINS` only appends explicit origins and a `*` entry is dropped); a requested `output_path` is rejected with `400` when it is a directory, is not `.mp4`, or resolves outside the configured output/workspace directories and the XDG data dir unless `PSD_TL_ALLOW_ANY_OUTPUT=1`, and an accepted path travels to the encoder resolved so the checked location is the deleted location; `root_api_main_entry.py` refuses a non-loopback `PSD_API_HOST` unless `PSD_TIMELAPSE_HOSTED=1` and validates `PSD_API_PORT` to exit 2; a raw exception message is only echoed while the process is loopback-bound. `X-Request-ID` is bound by `RequestController` middleware for the lifetime of one call and echoed on the response (`unit_api_local_surface.py` correlation tests). The hosted-profile half of this row (auth, tenancy, queue) is unbuilt and tracked as API-04. |
| In Progress | None |
| Risk | Hosted profile unbuilt |
| Updated | 2026-11-17 |

### DS-API-009: OpenAPI contract

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `GET /openapi.json` is the machine-readable promise: title `PSD Timelapse API`, exact 12 `(path, method)` pairs pinned by `unit_api_local_surface.DOCUMENTED_ROUTES`, every JSON success route typed with a `response_model` (`::test_openapi_documents_a_typed_body_for_every_json_success`), and every documented failure status mapped to the `ErrorResponse` schema (`::test_openapi_error_envelope_shape_is_documented`). Drift fails CI. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-17 |

### DS-API-010: PSD file upload (`POST /api/upload`)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | New `POST /api/upload` multipart endpoint accepts one `.psd` file, validates extension + size (`MAX_PSD_FILE_SIZE_BYTES`, 500 MB) + magic bytes (`8BPS`), saves to `workspace_dir/uploads/<uuid>.psd`, and returns `{path}`. Wired in `ApiController.__init__` as `surface_api_upload_controller.UploadController`. 7 unit tests in `modules/api/tests/unit_api_upload.py`: valid upload, missing file, non-PSD extension, oversize, bad magic, workspace-dir placement, UUID naming. `fixtures/openapi.json` documents `/api/upload`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-21 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| DESIGN.md | Visual and interaction design contract | [DESIGN.md](DESIGN.md) |