# PSD Timelapse — Web UI

A single web UI for operating the PSD → MP4 pipeline, organised as feature
units under `packages/`: `shared/` (API client, state hook, wire VOs, styles),
`shell/`, `input/`, `config/`, `run/`, `progress/`, `errors/`, and `output/`
are built for the **local** profile; `auth/`, `tenant/`, `upload/`, and
`jobs/` are spec-only units for the **hosted** profile (P3, unbuilt). It is a
control and observability surface only: every displayed value mirrors the API;
the browser never touches Scripting, Animator, Compositor, Renderer, or FFmpeg
internals, parses no PSD, and stores no secrets. Stack: Vite + TypeScript +
React 19.

## Prerequisites

- Node 24+ and `npm ci` from the repo root.
- The local profile assumes the `psd-api` service (from the repo root venv)
  running on `127.0.0.1:8000`.

## Quick Start

```bash
npm ci
npm run dev   # http://localhost:5173, with `psd-api` up
```

## Architecture

Feature units under `packages/` share a wire-client layer
(`shared/`); each unit owns its own `FRD.md`, `BACKLOG.md`, and test folder,
and the browser only mirrors the API surface.

### Project Structure

`shared/` holds the API client, state hook, wire VOs, and styles;
`shell/`, `input/`, `config/`, `run/`, `progress/`, `errors/`, `output/` are
the local-profile features; `auth/`, `tenant/`, `upload/`, `jobs/` are
spec-only hosted units.

## Available Scripts/Commands

See [Run](#run) and [Scripts](#scripts) below.

## Testing

```bash
npm test -- --run   # headless vitest single run (jsdom, mocked fetch)
```

## Contributing

Follow [../AGENTS.md](../AGENTS.md) worktree and check conventions; keep
route-table and error-envelope changes in sync with
[modules/api/FRD.md](../modules/api/FRD.md).

## License

[../LICENSE](../LICENSE) (see repo root).

### API contract

The shared client (`shared/src/surface_shared_api_controller.ts`) targets
exactly the reconciled local route table:

| Operation           | Method + Route                           |
| ------------------- | ---------------------------------------- |
| Health/state        | `GET  /api/health`                       |
| Config defaults     | `GET  /api/config`                       |
| Inspect PSD         | `POST /api/inspect`                      |
| Start render        | `POST /api/renders`                      |
| Progress            | `GET  /api/renders/{run_id}/progress`    |
| Result              | `GET  /api/renders/{run_id}`             |
| Cancel              | `POST /api/renders/{run_id}/cancel`      |
| Retry               | `POST /api/renders/{run_id}/retry`       |
| Output availability | `GET  /api/renders/{run_id}/output/meta` |
| Download MP4        | `GET  /api/renders/{run_id}/output`      |

This mirrors [modules/api/FRD.md](../modules/api/FRD.md) § 5.1 exactly (single
`/api` prefix, no version segment); keep both in sync when routes change.
Error payloads are `{error: {code, message, stage}}`; the code is the primary
machine value and both code and message are always rendered (unknown codes show
raw, never blank). Non-envelope bodies (e.g. FastAPI `detail`) fall back to
`HTTP_<status>` codes so nothing renders empty.

The **hosted** route table (spec-only, P3; no `/api/v1` segment) is in
[shared/FRD.md](shared/FRD.md) § 4.2: `GET /api/me`, `POST /api/uploads`,
`POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{id}`,
`GET /api/jobs/{id}/progress`, `POST /api/jobs/{id}/cancel`,
`GET /api/jobs/{id}/output`, `POST /api/jobs/{id}/retry`.

## Configuration

- `VITE_API_BASE` — API base URL. Default `http://127.0.0.1:8000`.
  Example: `VITE_API_BASE=http://127.0.0.1:8000 npm run dev`
  (put it in `.env.local` for persistence).
- `VITE_DEPLOYMENT` — build-time mode selection: `local` (default) or
  `hosted`. A `local` bundle contains no hosted code; `hosted` is reserved for
  P3 and is not functional yet (the hosted units are spec-only).

### Run

```bash
npm ci

# 1. Start the local API (from the repo root, with the project venv active):
psd-api            # bound to 127.0.0.1:8000

# 2. Start the web UI:
npm run dev        # http://localhost:5173
```

The API answers CORS for loopback origins only: it matches
`Access-Control-Allow-Origin` against a loopback regex and never installs a
wildcard, so `http://127.0.0.1:5173` is accepted against
`http://127.0.0.1:8000` and no dev proxy is needed (and none is configured —
the web UI talks cross-origin to the API directly). Serving from a
non-loopback host requires adding its origin to the API's configured CORS
extras.

### Scripts

| Script               | What it does                                                  |
| -------------------- | ------------------------------------------------------------- |
| `npm run dev`        | Vite dev server                                               |
| `npm run build`      | `tsc --noEmit` + Vite production build                        |
| `npm run preview`    | Vite preview of the production build                          |
| `npm test`           | vitest (watch)                                                |
| `npm test -- --run`  | headless single run (jsdom, fetch fully mocked)               |
| `npm run test:count` | vitest run + `tests/count-guard.mjs` asserting the test count |
| `npm run typecheck`  | `tsc --noEmit`                                                |

### Test suite → acceptance criteria map

Component tests render the real app against a mocked `fetch` router
(`tests/fixture_test_api.ts`); fake timers drive the 1 s poll intervals. AC ids:
local = LAC, hosted = HAC (see [shared/FRD.md](shared/FRD.md) § 6).

| Test file                                           | Proves                                                                                                                             |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `shared/tests/contract_shared_client.test.ts`       | LAC-006 (error-envelope parsing), LAC-008 (no auth), LAC-009 (route table), `VITE_API_BASE`                                        |
| `shell/tests/integration_shell_status.test.tsx`     | FR-001 / LAC-008: offline → obvious disconnected state + recovery; no pipeline assumptions                                         |
| `input/tests/integration_input_psd.test.tsx`        | FR-002: inspect gating (valid + `valid:false` + 4xx), keyboard operability                                                         |
| `config/tests/integration_config_output.test.tsx`   | FR-003: read-only defaults; config failure does not block render                                                                   |
| `run/tests/integration_start.test.tsx`              | LAC-002 (disabled while active, incl. CLI-started), LAC-003 (single-flight; 409 conflict: message + state refresh, no run adopted) |
| `progress/tests/integration_progress_bar.test.tsx`  | LAC-004 (verbatim mirroring; polling stops at terminal), FR-005 transient warning                                                  |
| `run/tests/integration_cancel.test.tsx`             | LAC-005 / FR-007: cancel route called, resulting state mirrored, no fabricated output                                              |
| `output/tests/integration_output_download.test.tsx` | LAC-007 / FR-008: download absent until `output/meta` `available:true`; never for failed runs                                      |
| `errors/tests/integration_errors_panel.test.tsx`    | LAC-006 / FR-006: code+message+stage, unknown codes raw, terminal run error surfaced, dismissible                                  |
| `run/tests/integration_retry.test.tsx`              | LAC-010 / FR-009: retry adopts the new `run_id`, old run no longer polled                                                          |
| `tests/acceptance_flow.test.tsx`                    | LAC-001 full walkthrough + LAC-009 request discipline (only `/api/*` reconciled routes)                                            |

### CI

The `web` job in [.github/workflows/ci.yml](../.github/workflows/ci.yml) runs
`npm ci` + `npm test -- --run` + `npm run build` on Node 24 with working
directory `packages/` (previously the `dashboard` job at `9f4385a`; the job
and lockfile follow the move to `packages/`).

### Manual walkthrough checklist (against a real API + fixture)

1. `psd-api` up → badge `API: CONNECTED`, config panel shows 1080×1920 / 30 / h264 / CRF 18 / yuv420p.
2. Kill the API → red `API: OFFLINE` banner within ~1s; restart → auto-recovers.
3. Type a fixture PSD path → **Inspect PSD** → layer summary; wrong path → actionable `INPUT_MISSING`/`INPUT_UNSUPPORTED`, Start stays disabled.
4. **Start render** → run id + progress bar mirror `/progress` at 1s; rapid double-click posts once.
5. Post a second render to the **same** API process while one is active → `409 ACTIVE_JOB_CONFLICT`, the UI keeps a single run. A CLI render started at the same time is a different process with its own reservation, so it completes independently and is not this check.
6. **Cancel render** → controller reports `cancelled`, badge mirrors it, retry appears.
7. On completion → Output panel links `Download MP4` only after `output/meta` says `available:true`.
8. **Retry render** → new run id adopted; polling moves to the new run.

### Accessibility & safety

- All controls are native `<button>` / labelled `<input>` (tab + Enter/Space),
  status regions use `role=status`, errors `role=alert`, the progress bar is a
  real `role=progressbar` with `aria-valuenow` from the API.
- No tokens, no localStorage/sessionStorage use, localhost default.

### Related documents

- [shared/FRD.md](shared/FRD.md) + [shared/BACKLOG.md](shared/BACKLOG.md) — shared client/state/wire types; local + hosted route tables, LAC/HAC namespaces
- [shell/FRD.md](shell/FRD.md) + [shell/BACKLOG.md](shell/BACKLOG.md) — app shell + API status
- [input/FRD.md](input/FRD.md) + [input/BACKLOG.md](input/BACKLOG.md) — local PSD select/inspect
- [config/FRD.md](config/FRD.md) + [config/BACKLOG.md](config/BACKLOG.md) — read-only config defaults
- [run/FRD.md](run/FRD.md) + [run/BACKLOG.md](run/BACKLOG.md) — start / cancel / retry
- [progress/FRD.md](progress/FRD.md) + [progress/BACKLOG.md](progress/BACKLOG.md) — verbatim progress mirror
- [errors/FRD.md](errors/FRD.md) + [errors/BACKLOG.md](errors/BACKLOG.md) — structured error panel
- [output/FRD.md](output/FRD.md) + [output/BACKLOG.md](output/BACKLOG.md) — download gate on `output/meta`
- [auth/FRD.md](auth/FRD.md) + [auth/BACKLOG.md](auth/BACKLOG.md) — hosted auth (spec-only)
- [tenant/FRD.md](tenant/FRD.md) + [tenant/BACKLOG.md](tenant/BACKLOG.md) — tenant workspace (spec-only)
- [upload/FRD.md](upload/FRD.md) + [upload/BACKLOG.md](upload/BACKLOG.md) — PSD upload (spec-only)
- [jobs/FRD.md](jobs/FRD.md) + [jobs/BACKLOG.md](jobs/BACKLOG.md) — hosted jobs (spec-only)
- [../modules/api/FRD.md](../modules/api/FRD.md) — the Python API contract this web UI mirrors
- [../ARCHITECTURE.md](../ARCHITECTURE.md)
