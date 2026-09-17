# PSD Timelapse — P2 Local Admin Dashboard

Vite + TypeScript + React single-page dashboard for operating **one local** PSD
→ MP4 render through the P1 Python API local profile. It is a control and
observability surface only: every displayed value mirrors the API; the browser
never touches Scripting, Animator, Compositor, Renderer, or FFmpeg internals,
parses no PSD, stores no secrets, and performs no auth (P2 local contract).

Stack choice: React, per the spec's locked default (Vite + TS + React).

## API contract

The client (`src/api/client.ts`) targets exactly the reconciled route table
(real Python API routes, incl. the P1-01 additions):

| Operation           | Method + Route                          |
| ------------------- | --------------------------------------- |
| Health/state        | `GET  /api/health`                      |
| Config defaults     | `GET  /api/config`                      |
| Inspect PSD         | `POST /api/inspect`                     |
| Start render        | `POST /api/renders`                     |
| Progress            | `GET  /api/renders/{run_id}/progress`   |
| Result              | `GET  /api/renders/{run_id}`            |
| Cancel              | `POST /api/renders/{run_id}/cancel`     |
| Retry               | `POST /api/renders/{run_id}/retry`      |
| Output availability | `GET  /api/renders/{run_id}/output/meta`|
| Download MP4        | `GET  /api/renders/{run_id}/output`     |

Dashboard PRD §4 mirrors this table exactly; keep both in sync when routes
change. Error payloads are `{error: {code, message, stage}}`; the code is the
primary machine value and both code and message are always rendered (unknown
codes show raw, never blank). Non-envelope bodies (e.g. FastAPI `detail`) fall
back to `HTTP_<status>` codes so nothing renders empty.

All ten reconciled routes above are live: P1-01 added `POST /api/inspect`,
`GET /api/renders/{run_id}/output/meta`, and `GET /api/renders/{run_id}/output`.

## Configuration

- `VITE_API_BASE` — API base URL. Default `http://127.0.0.1:8000`.
  Example: `VITE_API_BASE=http://127.0.0.1:8000 npm run dev`
  (put it in `.env.local` for persistence).

## Run

```bash
npm install

# 1. Start the local API (from the repo root, with the project venv active):
psd-api            # or the repo's equivalent entrypoint, bound to 127.0.0.1:8000

# 2. Start the dashboard:
npm run dev        # http://localhost:5173
```

The API answers CORS for loopback origins only: it matches
`Access-Control-Allow-Origin` against a loopback regex and never installs a wildcard,
so `http://127.0.0.1:5173` is accepted against `http://127.0.0.1:8000` and no dev
proxy is needed (and none is configured — the dashboard talks cross-origin to
the API directly). Serving this dashboard from a non-loopback host requires adding its
origin to the API's configured CORS extras.

## Scripts

```bash
npm test            # vitest (watch)
npm test -- --run   # headless single run (jsdom, fetch fully mocked)
npm run build       # tsc --noEmit + vite production build
npm run typecheck   # tsc --noEmit
```

## Test suite → acceptance criteria map

Component tests render the real `<App/>` against a mocked `fetch` router
(`tests/helpers/api.ts`); fake timers drive the 1s poll intervals.

| Test file              | Proves |
| ---------------------- | ------ |
| `tests/client.test.ts` | AC-006 parsing, AC-008 (no auth), AC-009 route table, `VITE_API_BASE` |
| `tests/status.test.tsx`| FR-001 / AC-008: offline → obvious disconnected state + recovery; no pipeline assumptions |
| `tests/inspect.test.tsx`| FR-002: inspect gating (valid + `valid:false` + 4xx), keyboard operability |
| `tests/config.test.tsx`| FR-003: read-only defaults; config failure doesn't block render |
| `tests/start.test.tsx` | AC-002 (disabled while active, incl. CLI-started), AC-003 (single-flight, 409 conflict: message + state refresh, no run adopted) |
| `tests/progress.test.tsx`| AC-004 (verbatim mirroring incl. non-recomputed percent; polling stops on COMPLETED/FAILED/CANCELLED), FR-005 transient warning |
| `tests/cancel.test.tsx`| AC-005 / FR-007: cancel route called, resulting state mirrored, no fabricated output |
| `tests/output.test.tsx`| AC-007 / FR-008: download absent until `output/meta` `available:true`; never for failed runs |
| `tests/errors.test.tsx`| AC-006 / FR-006: code+message+stage, unknown codes raw, malformed envelopes non-blank, terminal run error surfaced, dismissible |
| `tests/retry.test.tsx` | AC-010 / FR-009: retry adopts the NEW `run_id`, old run no longer polled |
| `tests/flow.test.tsx`  | AC-001 full walkthrough + AC-009 request discipline (only `/api/*` reconciled routes) |

## CI

`npm test -- --run` and `npm run build` are the two gates intended for the
future `dashboard-test` / `dashboard-build` jobs (Node 24). CI wiring is a
separate follow-up task — this package deliberately does not modify
`.github/`.

## Manual walkthrough checklist (against a real API + fixture)

1. `psd-api` up → badge `API: CONNECTED`, config panel shows 1080×1920 / 30 / h264 / CRF 18 / yuv420p.
2. Kill the API → red `API: OFFLINE` banner within ~1s; restart → auto-recovers.
3. Type a fixture PSD path → **Inspect PSD** → layer summary; wrong path → actionable `INPUT_MISSING`/`INPUT_UNSUPPORTED`, Start stays disabled.
4. **Start render** → run id + progress bar mirror `/progress` at 1s; rapid double-click posts once.
5. Post a second render to the **same** API process while one is active → `409 ACTIVE_JOB_CONFLICT`, dashboard keeps a single run. A CLI render started at the same time is a different process with its own reservation, so it completes independently and is not this check.
6. **Cancel render** → controller reports `cancelled`, badge mirrors it, retry appears.
7. On completion → Output panel links `Download MP4` only after `output/meta` says `available:true`.
8. **Retry render** → new run id adopted; polling moves to the new run.

## Accessibility & safety

- All controls are native `<button>` / labelled `<input>` (tab + Enter/Space),
  status regions use `role=status`, errors `role=alert`, the bar is a real
  `role=progressbar` with `aria-valuenow` from the API.
- No tokens, no localStorage/sessionStorage use, localhost default.

## Related documents

- [PRD.md](PRD.md) — P2 requirements and acceptance criteria.
- [BACKLOG.md](BACKLOG.md) — real condition and open work.
- [../../modules/api/FRD.md](../../modules/api/FRD.md) — the Python API contract this dashboard mirrors.
- [../../ARCHITECTURE.md](../../ARCHITECTURE.md) — the AES layer model behind the `surface_*` and `taxonomy_*` file names used here.
