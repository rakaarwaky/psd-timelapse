# Feature Backlog: Web UI config

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-003 (read-only config defaults) shipped and green.
- Blocked: None.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-003 | FR-003 | Basic output configuration | P2 | Done | `config/tests/integration_config_output.test.tsx` green in the 49-test run (the file was `tests/config.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |

## Blockers

None.

## Dependencies

The shared API client and state hook ([../shared/FRD.md](../shared/FRD.md)).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `config/tests/integration_config_output.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; `DASH-FR-003` row kept, test path updated to `config/tests/integration_config_output.test.tsx`. | @raka |
| 2026-09-15 | DASH-FR-003 executed: `tests/config.test.tsx` green in the 49-test run at `b8a624d`. | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
