# SPEC — P2-01: Local Admin Dashboard (TypeScript)

**Priority:** P2
**Task ID:** P2-01
**Branch:** `p2/dashboard-scaffold`
**Area:** `packages/dashboard/`

## Objective

Build the local admin web dashboard from `packages/dashboard/PRD.md` as a
TypeScript SPA that talks ONLY to the P1 Python API local profile. It must
satisfy AC-001..AC-010 of that PRD.

## Dependencies

- P1-01 must be merged first: it adds `/api/inspect`, `/api/renders/{id}/output`,
  `/api/renders/{id}/output/meta`, and the `{error:{code,message,stage}}` envelope.
- API base URL configurable (`VITE_API_BASE`, default `http://127.0.0.1:8000`).

## Stack (locked, keep minimal)

- Vite + TypeScript + React (or plain TS if the implementer argues smaller — but
  pick one and document it in `packages/dashboard/README.md`).
- No backend code in the dashboard package; no secrets in browser storage.
- Tests: Vitest + Testing Library for components; API layer mocked via fetch mock.
- `npm test` must work headless and be wired into CI.

## Screen / component scope

1. Status bar: API reachability (poll `/api/health`), controller state badge,
   active-run summary. Offline state must be obvious and recover.
2. Input panel: local PSD path field → `POST /api/inspect` → shows layer summary
   or actionable validation errors (code + message). Start disabled until valid.
3. Config panel: read-only view of `GET /api/config` defaults (width/height/fps/
   codec/crf). Editing config is OUT of scope.
4. Run controls: Start (`POST /api/renders`), disabled while a run is active
   (409 conflict → toast + state refresh, never double-submit); Cancel
   (`POST /api/renders/{id}/cancel`); Retry after terminal state
   (`POST /api/renders/{id}/retry`).
5. Progress panel: poll `GET /api/renders/{id}/progress` (1s interval, stop on
   terminal); stage, percent bar, message. Mirrors API state only — no client-side
   stage model.
6. Output panel: on COMPLETED poll `GET /api/renders/{id}/output/meta`, enable
   Download link → `/api/renders/{id}/output`. Show path + size.
7. Error panel: last structured error `{code, message, stage}` from any call.

## Non-negotiables

- Single-flight requests: while a start POST is in flight, UI cannot start another.
- All errors surface the API's machine code (e.g. `ACTIVE_JOB_CONFLICT`) plus
  human message; unknown codes render the raw string, never blank.
- Works without JWT/accounts/cloud (P2 contract).
- Keyboard-accessible controls, labelled.

## Acceptance criteria

- AC-001..AC-010 from `packages/dashboard/PRD.md §6` (copy table into tests).
- `npm test` green; `npm run build` green; both wired into CI as
  `dashboard-test` + `dashboard-build` jobs (Node 24).
- Vitest contract tests cover: health offline state, inspect happy/validation
  fail, start 409 conflict handling, progress polling stops on terminal,
  download link only when output meta available:true, error envelope rendering.

## Definition of Done

- Build + tests pass locally (`npm ci && npm test && npm run build`).
- README with run instructions against a locally started API (`psd-api`).
- Orchestrator walkthrough against real API + fixture passes (manual check script).
- Changes left uncommitted for review.
