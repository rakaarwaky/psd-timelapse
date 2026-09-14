# BACKLOG — Admin Dashboard

Real condition of `packages/dashboard`. Specification: [PRD](PRD.md). Nothing here is a
requirement, and nothing in the PRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P2 — local admin dashboard; TypeScript frontend over the API local profile.

Last verified: `develop @ 1633e52`, 2026-09-14 — **no test run recorded for this package**.
The suite has never been executed by the orchestrator.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| P2-01 — Vite + React 19 + TypeScript scaffold over the P1 API | 🔨 Present, unverified | 13 files in `src/` (AES surface/root naming: `surface_dashboard_*`, `root_dashboard_entry.ts`, `taxonomy_dashboard_api_vo.ts`), `vite.config.ts`, `tsconfig.json`. Never run: `npm test` has not been executed, so "it exists" is not "it works" |
| Test files | 🔨 Present, unverified | 11 test files in `tests/` (status, start, cancel, retry, progress, output, inspect, config, errors, flow, client) plus `setup.ts` |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| DASH-01 | Run `npm install && npm test && npm run build` here and record the output; only then can P2-01/P2-02 be called done | ⬜ Open | This is the last real gate before the P2 tier in the deployment-ready definition |
| DASH-02 | No CI job builds or tests this package | ⬜ Open | `.github/workflows/` contains no node/npm/vitest step at all (jobs: pytest, ruff + scoped mypy, bandit, lint-arwaky, package build). AGENTS.md "Definition of Done" and [DEPLOYMENT § 6](../../DEPLOYMENT.md) both assume a dashboard gate that does not exist |
| DASH-03 | Node version floor disagrees between the package and the install guide | ⬜ Open | `package.json` sets `engines.node >= 20`; [DEPLOYMENT § 1](../../DEPLOYMENT.md) requires Node ≥ 24. Pick one and make the other match |
| P2-02 | Dashboard → API integration test plus a local run walkthrough over PRD AC-001..AC-010 | ⏳ Queued | Depends on DASH-01; `tests/flow.test.tsx` covers part of the flow but has not been run |

## PRD acceptance coverage

[PRD § 6](PRD.md) lists AC-001..AC-010. None has individually recorded evidence: the vitest
files name the behaviors, and the PRD's own rule is that a browser test must not bypass the
Python API, but no run has been observed.
