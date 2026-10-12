# Feature Backlog: Web UI output

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: FR-008 (download gate on `output/meta`) shipped and green.
- Blocked: none locally; hosted tenant-scoped output is spec-only pending `API-04`.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-008 | FR-008 | Output retrieval and download | P2 | Done | `output/tests/integration_output_download.test.tsx` green in the 49-test run (the file was `tests/output.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |
| CLIENT-FR-009 | FR-008 (hosted half) | Output retrieval (tenant-scoped) | P3 | Deferred | Spec-only; tenant-scoped retrieval presumes `API-04` in modules/api. | Unassigned | API-04 | 2026-09-17 |

## Blockers

None locally. Hosted tenant-scoped output is blocked on `API-04` (modules/api).

## Dependencies

The shared API client's `output/meta` and download URLs ([../shared/FRD.md](../shared/FRD.md)).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `output/tests/integration_output_download.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; `DASH-FR-008` row kept, test path updated to `output/tests/integration_output_download.test.tsx`. Hosted retrieval recorded as spec-only (P3, unbuilt). | @raka |
| 2026-09-15 | DASH-FR-008 executed: `tests/output.test.tsx` green in the 49-test run at `b8a624d`. | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
