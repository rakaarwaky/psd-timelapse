# BACKLOG — API

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-09-16

## Progress Overview

Done: FR-API-001..FR-API-008 (local profile) shipped and green — `pytest modules/api -q` → 81 passed on this branch tip. The hosted-profile half of FR-API-008 (auth, tenancy, queue) is unbuilt and deferred as API-04.

## Backlog Status

### FR-API-001: Shared operation contract

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | One delegate-only controller (`surface_api_controller.py`) serves every operation; 81 tests green on this branch tip. Every route declares a `response_model` and its error statuses, and `GET /openapi.json` is the machine-readable promise (`unit_api_local_surface.py::test_openapi_json_is_served_with_the_documented_routes`, `::test_openapi_documents_a_typed_body_for_every_json_success`). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-16 |

### FR-API-002: Inspect or validate input

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/unit_api_inspect.py` green inside the 81-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-API-003: Start one render

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | The start route is exercised by `unit_api_controller.py` inside the 81-test run; `unit_api_local_surface.py` adds the rejected directory, non-`.mp4`, escaping-symlink, and 409-not-400 answers for its `output_path`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-API-004: Read state and progress

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | State/progress routes are exercised by `unit_api_controller.py` and `unit_api_container.py`. `GET /api/renders/{run_id}/view` adds one polled view over the same contract, returning `run_id`, `stage`, `progress`, `output_path` (null until a completed artifact exists) and `error` (null until the run stopped with one); four tests in `unit_api_local_surface.py` pin those five fields and the 400/404 answers. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-API-005: Cancel one render

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Cancel route green; `CANCELED_BY_CALLER` is the exact FRD § 8 code string, consumed verbatim by [packages/run/FRD.md](../../packages/run/FRD.md) § 4. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-API-006: Retrieve output metadata

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/unit_api_output.py` green; `/output/meta` and the download route are asserted against `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI. Status semantics are now explicit and typed: `200` on `/output/meta` always reports availability, `409` on `/output` means the run ended without an artifact (FAILED/CANCELLED), `404` means unknown run or a completed file that has since been deleted, and the download answers `FileResponse` with `video/mp4`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-API-007: `list_runs` has no route

| Aspect | Detail |
|--------|--------|
| State | Deferred |
| Done | FR-007 says "may", the controller keeps no run history, and it is not required for deploy; revisit if the web UI needs history. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-API-008: Profile and security enforcement

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | The local-profile rules are enforced — P1/P2 needs no JWT, accounts, or cloud credentials. Hardened at `0db31fc` and asserted in `unit_api_local_surface.py`: `allow_origins` no longer carries `"*"` (loopback matches `LOOPBACK_ORIGIN_REGEX` for `localhost`, `127/8` and `[::1]` on any port, `PSD_API_CORS_ORIGINS` only appends explicit origins and a `*` entry is dropped); a requested `output_path` is rejected with `400` when it is a directory, is not `.mp4`, or resolves outside the configured output/workspace directories and the XDG data dir unless `PSD_TL_ALLOW_ANY_OUTPUT=1`, and an accepted path travels to the encoder resolved so the checked location is the deleted location; `root_api_main_entry.py` refuses a non-loopback `PSD_API_HOST` unless `PSD_TIMELAPSE_HOSTED=1` and validates `PSD_API_PORT` to exit 2; a raw exception message is only echoed while the process is loopback-bound. The hosted-profile half of the FR (auth, tenancy, queue) is unbuilt and tracked as API-04. |
| In Progress | None |
| Risk | Hosted profile unbuilt |
| Updated | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| DESIGN.md | Visual and interaction design contract | [DESIGN.md](DESIGN.md) |
