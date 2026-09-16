# Feature Backlog: Admin Dashboard

FRD: [PRD.md](PRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: In Progress
Health: At Risk
Last Updated: 2026-09-16

## Current Condition

- Done: FR-001..FR-009 shipped and green — `npx vitest run` → 11 files / 49 tests passed and `npm run build` → OK (239.79 kB js chunk) at `b8a624d` (2026-09-15); the 11 test files cover status, start, cancel, retry, progress, output, inspect, config, errors, flow and client, plus `setup.ts`. Both gates now run in CI: `.github/workflows/ci.yml` has a `dashboard` job that does `npm install`, `npm test -- --run` and `npm run build` on Node 24 (`9f4385a`).
- In Progress: None
- Blocked: `P2-02` — the live AC-001..AC-010 walkthrough ran and 5 of its 8 steps are green with recorded evidence; the remaining three (conflict, cancel, download) need a second render in the same API process, which compositor `COMP-07` makes impossible until it is fixed.
- Next Action: Re-run README steps 5-7 once `COMP-07` lands, then close `P2-02` and the v1.0 "P2 dashboard verified" gate. The `X-F3` polish items are recorded against the walkthrough row, including the decision this run exposed: the mirrored percent reaches the DOM as `83.33333333333334`.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-001 | FR-001 | Dashboard shell and local API status | P2 | Done | `tests/status.test.tsx` green in the 49-test vitest run at `b8a624d` (2026-09-15). | @raka | None | 2026-09-15 |
| DASH-FR-002 | FR-002 | Input selection and inspection | P2 | Done | `tests/inspect.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| DASH-FR-003 | FR-003 | Basic output configuration | P2 | Done | `tests/config.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| DASH-FR-004 | FR-004 | Start one render | P2 | Done | `tests/start.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| DASH-FR-005 | FR-005 | State and progress display | P2 | Done | `tests/progress.test.tsx` and `tests/status.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| DASH-FR-006 | FR-006 | Error and log display | P2 | Done | `tests/errors.test.tsx` green in the 49-test run; API error codes are consumed per PRD § 4. | @raka | None | 2026-09-15 |
| DASH-FR-007 | FR-007 | Cancel active render | P2 | Done | `tests/cancel.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| DASH-FR-008 | FR-008 | Output retrieval and download | P2 | Done | `tests/output.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| DASH-FR-009 | FR-009 | Retry after terminal state | P2 | Done | `tests/retry.test.tsx` green in the 49-test run. | @raka | None | 2026-09-15 |
| P2-01 | FR-001..FR-009 | Vite + React 19 + TypeScript scaffold over the P1 API | P2 | Done | 13 files in `src/` (AES surface/root naming: `surface_dashboard_*`, `root_dashboard_entry.ts`, `taxonomy_dashboard_api_vo.ts`), `vite.config.ts`, `tsconfig.json`; vitest 49/49 and build OK at `b8a624d` (2026-09-15). | @raka | DASH-01 | 2026-09-15 |
| P2-02 | AC-001..AC-010 | Dashboard → API integration test plus a local run walkthrough over PRD AC-001..AC-010 | P2 | Blocked | Ran the README's 8-step checklist live at tip `5e7419b`: real `psd-api` (cpu backend) + Vite dev server on the worktree's own source, driven in headless Chromium with no mocked `fetch`. **5 steps green.** 1 — badge `API: CONNECTED` in 6 ms, config panel mirrors `1080×1920 / 30 / libx264 / CRF 18 / veryfast / yuv420p` and the managed output dir (AC-001, FR-003). 2 — killing the server turned the badge red with the offline banner in **759 ms** and the restart auto-recovered, with render controls disabled meanwhile (AC-008). 3a/3b — `/nope/missing.psd` rendered `INPUT_MISSING — PSD file not found: … (stage: validating)` in a `role=alert` region with Start disabled; the valid fixture produced `1 layer · …/sycan-pants.psd` and enabled Start (FR-002, AC-002, AC-006). 4 — a rapid double-click on Start posted **exactly one** `POST /api/renders`, the run id appeared, and `/progress` polled once per second with `role=progressbar` `aria-valuenow=83.33…` (AC-003, AC-004). 8 — Retry adopted a new run id (`b9f60f5e` → `28e6de8d`) and progress polling moved to it with zero further requests to the old id (AC-010); that retried run then hit `COMP-07` like every run after the first, so the id adoption is proven live and the retried render itself is not. **3 steps blocked by compositor `COMP-07`**, not by the dashboard: after the first render in a process, every later run is accepted and then fails with `Pipeline already running`, so steps 5-7 could not reach a second live run. `X-O1` sanity held (one `state` mirror per poll, no client-side recomputation); `X-F3` note: the mirrored percent reaches the DOM as `83.33333333333334`, so the non-recomputed-value rule is honoured but the display needs a rounding decision; `X-F1`'s unvirtualized layer list was not exercisable — both fixtures carry 1 layer. The API half of step 5 was proven separately: a request while a run is genuinely active returns **409 `ACTIVE_JOB_CONFLICT`**, and the dashboard disables Start in that state by design (AC-002), so its 409 render path stays covered only by `tests/start.test.tsx`. | @raka | DASH-01, compositor `COMP-07` | 2026-09-16 |
| DASH-01 | § 6 | Run `npm install && npm test && npm run build` here and record the output | P2 | Done | Re-run 2026-09-15 on the tree at `9f4385a`, node v24.11.0 / npm 11.6.1, using the three commands the CI job runs in that order: `npm install --no-audit --no-fund` → "added 51 packages in 2s", exit 0; `npx vitest run` → 11 files / 49 tests passed in 2.28s, exit 0; `npm run build` → 39 modules transformed, `dist/assets/index-DOGpcB7M.js` 239.79 kB (gzip 74.83 kB), exit 0. Two notes for anyone scripting this: bare `npm test` runs `vitest`, which stays alive in watch mode on a TTY, so the CI job calls `npm test -- --run`; and `npm ci` is not available (see `DASH-04`), so the job resolves with `npm install`. Last verified: `9f4385a` (the tree measured); recorded in `ba81666` and `779d716`. | @raka | DASH-02 | 2026-09-15 |
| DASH-02 | — | No CI job builds or tests this package | P2 | Done | Closed by the `dashboard` job in `.github/workflows/ci.yml` at `9f4385a` (2026-09-15): `npm install --no-audit --no-fund`, `npm test -- --run`, `npm run build`, on Node 24 via `setup-node`, working directory `packages/dashboard`. It runs on every push and PR like the other jobs. `WS-12` reddens the `security` job for an unrelated reason; the dashboard job itself passed its gates locally on the same tree. | @raka | None | 2026-09-15 |
| DASH-03 | — | Node version floor disagrees between the package and the install guide | P2 | Done | Resolved at `9f4385a` (2026-09-15) in favour of 24, the version [DEPLOYMENT § 1](../../DEPLOYMENT.md) and [README § CI](README.md) already named: `package.json` `engines.node` went `>=20` → `>=24`, and the CI job pins `node-version: "24"`. Node 20 hit end of life in April 2026. The PRD still pins no version, which is where a floor belongs if one is ever made contractual. | @raka | None | 2026-09-15 |
| DASH-04 | — | `DEPLOYMENT.md § 5` says `npm ci`, but no lockfile is tracked | P2 | Done | Resolved in `5e67aaa` (2026-09-16): dropped the root `.gitignore` `package-lock.json` line, committed the generated `packages/dashboard/package-lock.json`, repointed the CI `setup-node` cache key from `package.json` to `package-lock.json`, and changed the install step from `npm install --no-audit --no-fund` to `npm ci --no-audit --no-fund`. DEPLOYMENT.md § 5 already said `npm ci`, so it became true with no doc change. Validated on node v24.11.0 / npm 11.6.1: `rm -rf node_modules && npm ci` installs 211 packages reproducibly (exit 0) and `npm test -- --run` passes 49 tests across 11 files (exit 0). JS-dep pinning is now expressed by the committed lock. | @raka | DASH-01 | 2026-09-16 |

## Blockers

`P2-02` steps 5-7 are blocked by compositor `COMP-07`: on one long-lived `psd-api` process only the
first render can succeed, so the walkthrough cannot reach a second live run to exercise the conflict,
cancel and download paths. It is a compositor defect, not a dashboard one — the dashboard behaved
correctly on every run it was given, including refusing to fabricate a download link for the failed
runs (`No output for a failed run — the dashboard does not fabricate download links`).

## Dependencies

`P2-02` needs the API local profile, which is shipped (`P1-BASE`/`P1-01` in modules/api, Done). The
remaining walkthrough steps additionally need compositor `COMP-07` fixed.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 49 vitest tests / 11 files green 2026-09-15 on the `9f4385a` tree (`npx vitest run`, exit 0); the same suite runs in CI via the `dashboard` job. |
| CI coverage | Done | `.github/workflows/ci.yml` `dashboard` job: `npm ci` + `npm test -- --run` + `npm run build` on Node 24. Lockfile now tracked (`DASH-04`, `5e67aaa`), so the job installs reproducibly and caches on `package-lock.json`. |
| Build | Done | `npm run build` OK, 239.79 kB js chunk, 2026-09-15. |
| Scenario evidence | Blocked | PRD § 6 lists AC-001..AC-010. `P2-02` ran the live walkthrough at `5e7419b` and recorded per-step evidence for AC-001..AC-004, AC-006, AC-008 and AC-010 green against a real API. AC-005 (cancel) and AC-007 (download) are blocked by compositor `COMP-07`, which prevents a second live run in the same process; the dashboard's 409 conflict render path is unreachable by hand at all, because Start is disabled while a run is active, so it stays covered only by `tests/start.test.tsx`. |
| Docs | Done | [PRD.md](PRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-16 | `P2-02` walked live at `5e7419b` (merged-plan `X-T5`): headless Chromium against a real `psd-api` + Vite dev server, no mocked fetch. Steps 1, 2, 3, 4 and 8 green with recorded timings and request traces; steps 5-7 blocked by the newly opened compositor `COMP-07`. Health → At Risk until `COMP-07` lands. Corrected README's CORS claim. The loopback-only rule is a pre-existing control, not something this branch changed: `LOOPBACK_ORIGIN_REGEX` (`taxonomy_system_utility_vo.py:42`) landed at `0db31fc` and the merged plan records it under `X-S4` as verified with no findings. Re-probed live on this tree: `http://127.0.0.1:5173` gets its origin echoed in `access-control-allow-origin` and a 200 preflight; `http://evil.example` gets no header on a simple GET and `400 Disallowed CORS origin` on preflight. No wildcard is ever installed | @raka |
| 2026-09-16 | `DASH-04` Done (`5e67aaa`): un-ignored + committed `packages/dashboard/package-lock.json`, CI job switched to `npm ci` and caches on the lockfile; DEPLOYMENT.md § 5's `npm ci` is now true. Validated `npm ci` installs 211 pkgs and vitest passes 49/11 | @raka |
| 2026-09-15 | CI wiring landed (`9f4385a`): `dashboard` job runs install + vitest + build on Node 24 → `DASH-02` Done; `engines.node` raised to `>=24` → `DASH-03` Done; `DASH-01` re-run on that tree (49 tests, build OK, both exit 0); `DASH-04` opened for the untracked lockfile that blocks `npm ci` | @raka |
| 2026-09-15 | DASH-01 executed: 11 files / 49 tests passed, build OK at `b8a624d` — P2-01 called Done | @raka |
| 2026-09-15 | DASH-02/DASH-03 re-verified against CI workflows and `package.json` | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done rows | @raka |
