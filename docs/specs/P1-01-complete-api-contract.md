# SPEC — P1-01: Complete the Local Web API Contract

**Priority:** P1
**Task ID:** P1-01
**Branch:** `p1/complete-api-contract`
**Worktree:** `.worktrees/p1-api`
**Module:** `modules/api/`

## Objective

Bring the P1 local Web API up to its FRD contract (`modules/api/FRD.md`) so the
P2 admin dashboard can operate the full pipeline over HTTP without touching
pipeline internals. Add the two missing operations and align error/output
payloads with the contract.

## Current state (verified)

`modules/api/src/surface_api_controller.py` exposes under `/api`:

| Route | Status |
|-------|--------|
| `GET /health` | exists |
| `GET /config` | exists |
| `POST /renders` | exists (FR-003) |
| `GET /renders/{id}/progress` | exists (FR-004) |
| `GET /renders/{id}` | exists (result) |
| `POST /renders/{id}/cancel` | exists (FR-005) |
| `POST /renders/{id}/retry` | exists |
| `POST /inspect` | ❌ MISSING (FR-002) |
| `GET /renders/{id}/output` (download) | ❌ MISSING (FR-006) |

Errors currently return FastAPI's `{"detail": "..."}`. The dashboard contract
(`packages/dashboard/PRD.md §4`) requires `{"error": {"code", "message", ...}}`.

## Scope — the 3 changes required

### 1. FR-002 — Inspect/validate input (no render, no state mutation)

`POST /api/inspect` body `{"input_path": "<local psd>"}` →

- Validates the path is a `.psd` and exists; delegates real PSD validation to
  the Scripting layer, NOT a re-implementation in the API. Use
  `ScriptingAggregate.validate_psd(file_path) -> PsdInfoVO` and
  `.parse_psd(...)` (already available; confirmed in
  `modules/shared/src/scripting/contract_scripting_aggregate.py`).
- On success returns `200` `{"valid": true, "summary": {...}, "layer_count": N,
  "layers": [ {name, classification, bounds} ... ]}` (transport of the
  Scripting result; the exact subset is up to you, must be non-empty and honest).
- On validation failure returns the structured error (§3) with a 4xx status.
- MUST NOT start a render or change controller state (assert
  `orchestrator.get_state()` unchanged after the call in a test).

### 2. FR-006 — Retrieve output / download the MP4

`GET /api/renders/{id}/output` →

- If the run is not `COMPLETED` or the video file is missing: return structured
  error, code `OUTPUT_UNAVAILABLE` (§3), **never** a fake link (FRD §FR-006 rule).
- If available: `FileResponse` of the MP4 with
  `media_type="video/mp4"`, `filename="<stem>.mp4"`, and `Content-Length`.
- Add `GET /api/renders/{id}/output/meta` returning
  `{"available": bool, "video_path", "size_bytes", "state"}` so the dashboard can
  render a disabled/enabled download button before fetching.

### 3. Structured error envelope (FR-001, FR-008)

All API error responses (including the existing ones and `start` conflicts)
must serialize as:

```json
{ "error": { "code": "ACTIVE_JOB_CONFLICT",
             "message": "<human readable>",
             "stage": "<pipeline stage or null>" } }
```

- Map `SystemErrorCode` / module errors → a stable `code` string (reuse the
  taxonomy enum `.value`; do not invent new strings).
- HTTP status mapping must keep existing semantics (conflict→409, bad input→400,
  not found→404, output-unavailable→409 or 404, else 500).
- Implement via a FastAPI `exception_handler` or a small helper — keep the
  surface delegating, no business logic in the API (AES: API is a surface).

## Out of scope

- Run history / `GET /runs` (FR-007 "may" — orchestrator keeps no history).
  Do NOT add a fake/in-memory history list. Deferred.
- Auth, multi-tenancy, hosted profile, CORS changes, uploads (multipart).
- Any change to Scripting/Animator/Compositor/Renderer/System internals.

## Constraints

- Follow AES (`RULES_AES.md`): `modules/api/src/` = surface layer, may import
  shared taxonomy + system aggregate + scripting aggregate; must not import
  sibling capability internals directly. New files keep `surface_api_*` naming.
- `from __future__ import annotations`, full type hints, no `Any` leak, no
  `# type: ignore` / `# noqa` (fix-bypass rule).
- Must pass `ruff check modules/api`, `mypy` (system+api config), and
  `lint-arwaky-cli scan modules/api`.
- Do not touch `packages/`, `modules/system/`, or the P0 pipeline.

## Acceptance criteria

- AC-1: `POST /api/inspect` with valid fixture returns 200 + non-empty layer
  summary and does not change controller state.
- AC-2: `POST /api/inspect` with a missing/non-psd path returns 4xx structured
  error with a code, message; no exception traceback body.
- AC-3: `GET /api/renders/{id}/output` on a COMPLETED run downloads MP4
  (`video/mp4`); on a non-terminal/failed run returns structured
  `OUTPUT_UNAVAILABLE` error, not a link.
- AC-4: Every error response across the API matches the `{error:{code,message,stage}}`
  shape (assert in tests for at least start-conflict + unknown-run + inspect-fail).
- AC-5: Existing 7 API unit tests still pass (update any that assert `detail`).

## Required tests (`modules/api/tests/`)

Extend `unit_api_controller.py` (or add `unit_api_inspect.py`,
`unit_api_output.py`):

- inspect valid / inspect missing-file / inspect non-psd
- output meta before completion (`available:false`)
- output download on a completed run (drive controller to completed with a tiny
  fixture or a stubbed result, then assert FileResponse media type + bytes)
- output unavailable error path
- error envelope shape for a 409 conflict

Use `fastapi.testclient.TestClient` (already the pattern in the existing tests).

## Definition of Done

- All AC pass; new tests pass; `pytest modules/api -q` green.
- Diff reviewed by orchestrator; no unrelated files changed.
- No `type: ignore`/`noqa` added.
- FRD `modules/api/FRD.md` status line may be updated to note local-profile
  operations implemented (if you change it, keep it truthful).

## Validation steps (orchestrator runs these)

```bash
cd .worktrees/p1-api
.venv/bin/python -m pytest modules/api -q
ruff check modules/api
.venv/bin/python -m mypy --config-file mypy-system.ini modules/api/src modules/system/src
git diff --stat   # expect only modules/api/* (+ maybe FRD status line)
```
