# Feature Backlog: Web UI run

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-004 / FR-007 / FR-009 local halves shipped and green.
- Blocked: none locally; hosted cancel/retry are spec-only pending `API-04`.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-004 | FR-004 | Start one render | P2 | Done | `run/tests/integration_start.test.tsx` green in the 49-test run (the file was `run/tests/integration_start.test.tsx` under `packages/dashboard` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |
| DASH-FR-007 | FR-007 | Cancel active render | P2 | Done | `run/tests/integration_cancel.test.tsx` green in the 49-test run (pre-move paths as of that commit). | @raka | None | 2026-09-17 |
| DASH-FR-009 | FR-009 | Retry after terminal state | P2 | Done | `run/tests/integration_retry.test.tsx` green in the 49-test run (pre-move paths as of that commit). | @raka | None | 2026-09-17 |

## Blockers

None locally. Hosted job cancel/retry (`POST /api/jobs/{id}/cancel`, `POST /api/jobs/{id}/retry`) are spec-only and blocked on `API-04` (modules/api).

## Dependencies

The shared API client and state hook ([../shared/FRD.md](../shared/FRD.md)).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `run/tests/{start,cancel,retry}.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; DASH-FR-004/007/009 rows kept, test paths updated to `run/tests/`. Hosted cancel/retry recorded as spec-only (P3, unbuilt). | @raka |
| 2026-09-15 | DASH-FR-004/007/009 executed: start/cancel/retry tests green in the 49-test run at `b8a624d`. | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
