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
| DASH-FR-002 | FR-002 | Input selection and inspection | P2 | Done | `input/tests/integration_input_psd.test.tsx` green in the 49-test run (the file was `tests/inspect.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |
| INSPECT-LAT-001 | FR-002 | Record inspect-latency profiling decision (U2) | P3 | Done | `inspect` on the largest committed multi-layer fixture (`fixtures/sycan-front-shirt.psd`, 5.7 MB, 4 layers) measured 0.60 s / 0.68 s / 0.70 s wall-clock over three runs (median 0.68 s); under the ~2 s threshold. Decision: accept current latency; no metadata-only gate required, no code change this cycle. cProfile (2026-09-17): 6072 calls, 0.139 s in-process; top cumulative entries: `_process_layers` 0.133 s, `_oriented_extent` 0.079 s, `oriented_extent` 0.079 s. | @raka | None | 2026-09-17 |

## Blockers

None.

## Dependencies

The shared API client and state hook ([../shared/FRD.md](../shared/FRD.md)).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `input/tests/integration_input_psd.test.tsx` green in the 49-test run. |
| CI coverage | Done | Runs in the web job (`npm test -- --run`). |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | `INSPECT-LAT-001`: recorded U2 profiling decision on the `inspect` command — median wall-clock 0.68 s on `fixtures/sycan-front-shirt.psd`; decision: accept current latency. | @raka |
| 2026-09-17 | Merged single web frontend: unit split out of `packages/dashboard`; `DASH-FR-002` row kept, test path updated to `input/tests/integration_input_psd.test.tsx`. Hosted upload stays in [../upload/FRD.md](../upload/FRD.md). | @raka |
| 2026-09-15 | DASH-FR-002 executed: `tests/inspect.test.tsx` green in the 49-test run at `b8a624d`. | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
