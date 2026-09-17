# Feature Backlog: Web UI input

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-002 (select/inspect one local PSD) shipped and green.
- Blocked: None.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-002 | FR-002 | Input selection and inspection | P2 | Done | `tests/input_psd.test.tsx` green in the 49-test run (the file was `tests/inspect.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |

## Blockers

None.

## Dependencies

The shared API client and state hook ([../shared/FRD.md](../shared/FRD.md)).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `input/tests/input_psd.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; `DASH-FR-002` row kept, test path updated to `input/tests/input_psd.test.tsx`. Hosted upload stays in [../upload/FRD.md](../upload/FRD.md). | @raka |
| 2026-09-15 | DASH-FR-002 executed: `tests/inspect.test.tsx` green in the 49-test run at `b8a624d`. | @raka |
