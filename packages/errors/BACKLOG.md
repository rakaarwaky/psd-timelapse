# Feature Backlog: Web UI errors

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-006 (structured error panel) shipped and green.
- Blocked: none locally; hosted quota/entitlement states are spec-only pending `API-04`.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-006 | FR-006 | Error and log display | P2 | Done | `errors/tests/integration_errors_panel.test.tsx` green in the 49-test run; API error codes are consumed per the shared § 4 error-envelope contract (the file was `tests/errors.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |
| CLIENT-FR-010 | FR-006 (hosted half) | Hosted error, quota, and entitlement states | P3 | Deferred | Spec-only; quota/entitlement responses exist in no deployed profile (`API-04` in modules/api). | Unassigned | API-04 | 2026-09-17 |

## Blockers

None locally. Hosted error/quota states are blocked on `API-04` (modules/api).

## Dependencies

The shared error-envelope parsing ([../shared/FRD.md](../shared/FRD.md) § 4.1).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `errors/tests/integration_errors_panel.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; `DASH-FR-006` row kept, test path updated to `errors/tests/integration_errors_panel.test.tsx`. Hosted error states recorded as spec-only (P3, unbuilt). | @raka |
| 2026-09-15 | DASH-FR-006 executed: `tests/errors.test.tsx` green in the 49-test run at `b8a624d`. | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
