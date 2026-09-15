# Feature Backlog: Admin Dashboard

FRD: [PRD.md](PRD.md)
State: In Progress
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-009 shipped and green — `npx vitest run` → 11 files / 49 tests passed and `npm run build` → OK (239.79 kB js chunk) at `b8a624d` (2026-09-15); the 11 test files cover status, start, cancel, retry, progress, output, inspect, config, errors, flow and client, plus `setup.ts`.
- In Progress: None
- Blocked: None
- Next Action: Walk PRD AC-001..AC-010 against a live local API and record per-AC evidence (P2-02).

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
| P2-02 | AC-001..AC-010 | Dashboard → API integration test plus a local run walkthrough over PRD AC-001..AC-010 | P2 | Ready | The automated half exists (`flow.test.tsx` in the 49-test run); no per-AC walkthrough against a live local API has been observed. | Unassigned | DASH-01 | 2026-09-15 |
| DASH-01 | § 6 | Run `npm install && npm test && npm run build` here and record the output | P2 | Done | vitest and build executed 2026-09-15 at `b8a624d`: 11 files / 49 tests passed, build OK (239.79 kB js chunk). | @raka | None | 2026-09-15 |
| DASH-02 | — | No CI job builds or tests this package | P2 | Ready | Verified again 2026-09-15: `.github/workflows/` contains no node/npm/vitest step at all (jobs: pytest, ruff + scoped mypy, bandit, lint-arwaky, package build); AGENTS.md's Definition of Done and [DEPLOYMENT § 6](../../DEPLOYMENT.md) assume a dashboard gate that does not exist, and no PRD section promises one — the missing commitment is part of the finding. | Unassigned | None | 2026-09-15 |
| DASH-03 | — | Node version floor disagrees between the package and the install guide | P2 | Ready | `package.json` sets `engines.node >= 20` while [DEPLOYMENT § 1](../../DEPLOYMENT.md) requires Node ≥ 24; the PRD pins no version; pick one and make the other match. | Unassigned | None | 2026-09-15 |

## Blockers

None.

## Dependencies

`P2-02` needs the API local profile, which is shipped (`P1-BASE`/`P1-01` in modules/api, Done) — nothing open blocks it.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 49 vitest tests / 11 files green 2026-09-15 at `b8a624d`; run locally — no CI job executes them (`DASH-02`). |
| CI coverage | Ready | `.github/workflows/` has no dashboard job; closing `DASH-02` gives the suite a gate. |
| Build | Done | `npm run build` OK, 239.79 kB js chunk, 2026-09-15. |
| Scenario evidence | Ready | PRD § 6 lists AC-001..AC-010; none has observed per-AC evidence against a live local API — that walkthrough is `P2-02`. |
| Docs | Done | [PRD.md](PRD.md) is specification-only; status lives in this file. |

## Deferred

None.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | DASH-01 executed: 11 files / 49 tests passed, build OK at `b8a624d` — P2-01 called Done | @raka |
| 2026-09-15 | DASH-02/DASH-03 re-verified against CI workflows and `package.json` | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done rows | @raka |
