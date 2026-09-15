# BACKLOG — Admin Dashboard

PRD: [PRD](PRD.md)
Tier: P2
State: ⬜ Open
Next action: Walk PRD AC-001..AC-010 against a live local API and record per-AC evidence (closes P2-02).
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `npx vitest run` → 11 files / 49 tests passed; `npm run build` → OK (239.79 kB js chunk)

Real condition of `packages/dashboard`. Nothing here is a requirement, and nothing in
the PRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P2 — local admin dashboard; TypeScript frontend over the API local profile.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| P2-01 | — | Vite + React 19 + TypeScript scaffold over the P1 API | P2 | ✅ Done | `npx vitest run` → 49 tests passed and `npm run build` → OK (239.79 kB js chunk) at `develop @ 62d1bf0` (2026-09-15). 13 files in `src/` (AES surface/root naming: `surface_dashboard_*`, `root_dashboard_entry.ts`, `taxonomy_dashboard_api_vo.ts`), `vite.config.ts`, `tsconfig.json` | — |
| — | — | Test files | P2 | ✅ Done | 11 test files in `tests/` (status, start, cancel, retry, progress, output, inspect, config, errors, flow, client) plus `setup.ts`; all run green 2026-09-15 | — |
| DASH-01 | — | Run `npm install && npm test && npm run build` here and record the output; only then can P2-01/P2-02 be called done | P2 | ✅ Done | vitest and build executed at `develop @ 62d1bf0` on 2026-09-15: 11 files / 49 tests passed, build OK (239.79 kB js chunk) | — |
| DASH-02 | — | No CI job builds or tests this package | P2 | ⬜ Open | verified again 2026-09-15: `.github/workflows/` contains no node/npm/vitest step at all (jobs: pytest, ruff + scoped mypy, bandit, lint-arwaky, package build). AGENTS.md "Definition of Done" and [DEPLOYMENT § 6](../../DEPLOYMENT.md) both assume a dashboard gate that does not exist | — |
| DASH-03 | — | Node version floor disagrees between the package and the install guide | P2 | ⬜ Open | `package.json` sets `engines.node >= 20`; [DEPLOYMENT § 1](../../DEPLOYMENT.md) requires Node ≥ 24. Pick one and make the other match | — |
| P2-02 | AC-001..AC-010 | Dashboard → API integration test plus a local run walkthrough over PRD AC-001..AC-010 | P2 | ⬜ Open | 49 vitest tests now pass (incl. flow.test.tsx); the manual AC-001..AC-010 walkthrough against a live local API is still not done | DASH-01 (Done) |

## PRD acceptance coverage

[PRD § 6](PRD.md) lists AC-001..AC-010. None has individually recorded per-AC evidence:
the vitest suite (49 tests, run 2026-09-15 at `62d1bf0`) names the behaviors, and the
PRD's own rule is that a browser test must not bypass the Python API, but no per-AC
walkthrough against a live local API has been observed (`P2-02`).
