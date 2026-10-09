# Feature Backlog: Web UI shell

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-001 (shell + API status) shipped and green — the unit's test file is green in the 49-test run.
- Blocked: None.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-001 | FR-S1 | Dashboard shell and local API status | P2 | Done | `tests/shell_status.test.tsx` green in the 49-test vitest run (the file was `tests/status.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |

## Blockers

None.

## Dependencies

The shared state hook ([../shared/FRD.md](../shared/FRD.md)); no own dependencies.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `shell/tests/shell_status.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; `DASH-FR-001` row kept, test path updated to `shell/tests/shell_status.test.tsx`. | @raka |
| 2026-09-15 | DASH-FR-001 executed: `tests/status.test.tsx` green in the 49-test run at `b8a624d`. | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
