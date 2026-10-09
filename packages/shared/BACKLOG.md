# Feature Backlog: Web UI shared

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: the local web UI is green — 11 test files / 49 tests pass and `npm run build` → OK. `DASH-01` evidence paths below are pre-move paths as of `9f4385a`; the same suite now lives under `packages/` (`packages/*/tests/`, `packages/tests/`).
- Done: `P2-02` re-walk closed at `f983641`; its evidence paths are likewise pre-move.
- Done: `CLIENT-01` closed in this change: the hosted route table in [FRD.md](FRD.md) § 4.2 is rewritten without the `/api/v1` version segment, aligned with modules/api/FRD.md § 5.1 — the spec-alignment gap is gone.
- Blocked: none locally; the hosted table (FRD § 4.2) is spec-only until `API-04` lands.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-001 | FR-S2..S3 (shell + status, absorbed by the shell unit) | Dashboard shell and local API status | P2 | Done | `tests/status.test.tsx` green in the 49-test vitest run at `b8a624d` (2026-09-15). Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-002 | FR-S1 (input, absorbed by the input unit) | Input selection and inspection | P2 | Done | `tests/inspect.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-003 | FR-S1 (config, absorbed by the config unit) | Basic output configuration | P2 | Done | `tests/config.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-004 | FR-S1 (run, absorbed by the run unit) | Start one render | P2 | Done | `run/tests/integration_start.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-005 | FR-S3 (progress, absorbed by the progress unit) | State and progress display | P2 | Done | `tests/progress.test.tsx` and `tests/status.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-006 | FR-S1 (errors, absorbed by the errors unit) | Error and log display | P2 | Done | `tests/errors.test.tsx` green in the 49-test run; API error codes are consumed per the § 4 error-envelope contract. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-007 | FR-S1 (run, absorbed by the run unit) | Cancel active render | P2 | Done | `run/tests/integration_cancel.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-008 | FR-S1 (output, absorbed by the output unit) | Output retrieval and download | P2 | Done | `tests/output.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-FR-009 | FR-S1 (run, absorbed by the run unit) | Retry after terminal state | P2 | Done | `run/tests/integration_retry.test.tsx` green in the 49-test run. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-01 | § 6 | Run `npm install && npm test && npm run build` here and record the output | P2 | Done | 11 files / 49 tests passed, build OK (239.79 kB js chunk) at `b8a624d`; re-run on the `9f4385a` tree on Node 24: `npm install --no-audit --no-fund` (exit 0), `npx vitest run` → 11 files / 49 passed (exit 0), `npm run build` → 39 modules, `index-DOGpcB7M.js` 239.79 kB (gzip 74.83 kB), exit 0. Paths as of `9f4385a`; the suite now lives under `packages/`. | @raka | DASH-02 | 2026-09-15 |
| DASH-02 | — | No CI job builds or tests this package | P2 | Done | Closed by the `dashboard` job in `.github/workflows/ci.yml` at `9f4385a` (Node 24; `npm ci` + `npm test -- --run` + `npm run build`). Paths as of that commit; the job now runs against `packages/`. | @raka | None | 2026-09-15 |
| DASH-03 | — | Node version floor disagrees between the package and the install guide | P2 | Done | Resolved at `9f4385a` in favour of 24: `package.json` `engines.node` `>=20` → `>=24`, CI job pins `node-version: "24"`. Paths as of that commit. | @raka | None | 2026-09-15 |
| DASH-04 | — | `DEPLOYMENT.md § 5` says `npm ci`, but no lockfile is tracked | P2 | Done | Resolved in `5e67aaa`: un-ignored + committed the lockfile, CI caches on it and installs with `npm ci`. Validated: `npm ci` installs 211 packages, vitest 49/11 green. Paths as of that commit; the lockfile is now `packages/package-lock.json`. | @raka | DASH-01 | 2026-09-16 |
| DASH-05 | LAC-010 / FR-009 | Cancel publishes a terminal state while the controller still holds the run, so the next Retry/Start inside ~0.4 s is refused with 409 `ACTIVE_JOB_CONFLICT` `stage: cancelled` | P2 | Done | Closed at `f983641` (`SYSTEM-06` fix in `modules/system` + `modules/compositor`): terminal publication and slot release are now one atomic step; first Retry click adopted the new run id in 269 ms, no 409, live re-walked. | @raka | `SYSTEM-06` | 2026-09-17 |
| P2-01 | FR-S1..S4 | Vite + React 19 + TypeScript scaffold over the P1 API | P2 | Done | 13 files (AES surface/root naming, now `surface_shared_*` / `surface_shell_*` / `surface_<unit>_*` and `root_web_main_entry.ts`), `vite.config.ts`, `tsconfig.json`; vitest 49/49 and build OK at `b8a624d`. | @raka | DASH-01 | 2026-09-15 |
| P2-02 | LAC-001..LAC-010 | Web UI → API integration test plus a local run walkthrough over LAC-001..LAC-010 | P2 | Done | All 8 README steps walked live against a real `psd-api` (cpu backend, no mocked fetch) at `78824b4`; step 8 passes on the first Retry click after `f983641` (new run id adopted in 269 ms, `/api/health` already reports the new run's stage). Evidence: `.qwen/tmp/xt5-walk-evidence.json`. Paths as of `f983641` (pre-move). | @raka | DASH-01; compositor `COMP-07` closed at `a5fb0b0`; `DASH-05` | 2026-09-17 |
| CLIENT-FR-001..010 | § 4.2 | Hosted web client (auth, tenant, upload, jobs, output, hosted errors) | P3 | Deferred | Spec-only: the hosted route table in FRD § 4.2 is written; no hosted code exists. Blocked on `API-04` in modules/api. | Unassigned | API-04 | 2026-09-17 |
| P3-SAAS | § 4.2 | Hosted SaaS multi-user: accounts, tenancy, upload, queue, public API, billing states | P3 | Deferred | Out of P2 by design; upstream `API-04` (modules/api) must build the hosted profile first. | Unassigned | API-04 | 2026-09-17 |
| CLIENT-01 | § 4.2 | Hosted route table assumed `/api/v1/*` routes the API FRD does not define | P3 | Closed | Closed in this change: FRD § 4.2 is rewritten without the version segment, aligned with modules/api/FRD.md § 5.1 — the spec-alignment gap is gone. | @raka | — | 2026-09-17 |

### Test → AC Map

Component tests render the real app against a mocked `fetch` router (`packages/tests/fixture_test_api.ts`); fake timers drive the 1 s poll intervals.

| Test file | Proves |
|---|---|
| `packages/shared/tests/contract_shared_client.test.ts` | LAC-006 (error-envelope parsing), LAC-008 (no auth), LAC-009 (route table), `VITE_API_BASE` |
| `packages/shell/tests/integration_shell_status.test.tsx` | FR-001 / LAC-008: offline → obvious disconnected state + recovery; no pipeline assumptions |
| `packages/input/tests/integration_input_psd.test.tsx` | FR-002: inspect gating (valid + `valid:false` + 4xx), keyboard operability |
| `packages/config/tests/integration_config_output.test.tsx` | FR-003: read-only defaults; config failure does not block render |
| `packages/run/tests/integration_start.test.tsx` | LAC-002 (disabled while active, incl. CLI-started), LAC-003 (single-flight; 409 conflict: message + state refresh, no run adopted) |
| `packages/progress/tests/integration_progress_bar.test.tsx` | LAC-004 (verbatim mirroring; polling stops at terminal), FR-005 transient warning |
| `packages/run/tests/integration_cancel.test.tsx` | LAC-005 / FR-007: cancel route called, resulting state mirrored, no fabricated output |
| `packages/output/tests/integration_output_download.test.tsx` | LAC-007 / FR-008: download absent until `output/meta` `available:true`; never for failed runs |
| `packages/errors/tests/integration_errors_panel.test.tsx` | LAC-006 / FR-006: code+message+stage, unknown codes raw, terminal run error surfaced, dismissible |
| `packages/run/tests/integration_retry.test.tsx` | LAC-010 / FR-009: retry adopts the new `run_id`, old run no longer polled |
| `packages/tests/acceptance_flow.test.tsx` | LAC-001 full walkthrough + LAC-009 request discipline (only `/api/*` reconciled routes) |

## Blockers

None locally. The hosted table (FRD § 4.2) is unreachable until `API-04` (modules/api) builds the hosted profile.

## Dependencies

The local suite needs only the API local profile (shipped, `P1-BASE`/`P1-01` in modules/api). Everything hosted routes through `API-04`.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 49 vitest tests / 11 files green (re-run on this tree after the move to `packages/`, exit 0); the same suite runs in CI via the web job. |
| CI coverage | Done | `.github/workflows/ci.yml` web job: `npm ci` + `npm test -- --run` + `npm run build` on Node 24, working directory `packages/`. |
| Build | Done | `npm run build` OK at `b8a624d` (239.79 kB js chunk); re-run green after the move. |
| Scenario evidence | Done | Live per-AC evidence from the `P2-02` walk at `78824b4` and the first-click retry at `f983641` (`.qwen/tmp/xt5-walk-evidence.json`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: absorbed `packages/dashboard` and `packages/client` into `packages/` feature units. AC namespaces renumbered to LAC-001..LAC-010 and HAC-001..HAC-010; hosted table rewritten without the `/api/v1` segment (CLIENT-01 closed); DASH/P2 evidence paths annotated as pre-move (`9f4385a` / `f983641`). | @raka |
| 2026-09-17 | `DASH-05` closed at `f983641` (the `SYSTEM-06` fix); `P2-02` In Progress → Done | @raka |
| 2026-09-16 | `P2-02` re-walk at `78824b4`: all 8 steps reached live; step 8 passed on the second click (`DASH-05` opened against `modules/system`) | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`); migrated to format v3 | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
