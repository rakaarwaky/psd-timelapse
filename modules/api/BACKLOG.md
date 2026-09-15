# Feature Backlog: Web API Transport

FRD: [FRD.md](FRD.md)
State: Refinement
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-006 and the local-profile half of FR-008 shipped and green — `pytest modules/api -q` → 43 passed at `b8a624d` (2026-09-15); the P1 contract half (`/inspect`, output download, `/output/meta`, error envelope) merged as `61072a3` (PR #51, 2026-09-14).
- In Progress: None
- Blocked: None — the module has no work started, pending the API-01 spec decision.
- Next Action: Decide API-01 — PRD WebSocket promise vs FRD § 3 transport choice — before any transport work starts.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| API-FR-001 | FR-001 | Shared operation contract | P1 | Done | One delegate-only controller (`surface_api_controller.py`) serves every operation; 43 tests green at `b8a624d`. | @raka | None | 2026-09-15 |
| API-FR-002 | FR-002 | Inspect or validate input | P1 | Done | `tests/unit_api_inspect.py` green inside the 43-test run. | @raka | None | 2026-09-15 |
| API-FR-003 | FR-003 | Start one render | P1 | Done | The start route is exercised by `unit_api_controller.py` inside the 43-test run. | @raka | None | 2026-09-15 |
| API-FR-004 | FR-004 | Read state and progress | P1 | Done | State/progress routes are exercised by `unit_api_controller.py` and `unit_api_container.py`. | @raka | None | 2026-09-15 |
| API-FR-005 | FR-005 | Cancel one render | P1 | Done | Cancel route green; `CANCELED_BY_CALLER` is the exact FRD § 8 code string, consumed verbatim by [packages/dashboard/PRD.md](../../packages/dashboard/PRD.md) § 4. | @raka | None | 2026-09-15 |
| API-FR-006 | FR-006 | Retrieve output metadata | P1 | Done | `tests/unit_api_output.py` green; `/output/meta` and the download route are asserted against `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI. | @raka | None | 2026-09-15 |
| API-FR-008 | FR-008 | Profile and security enforcement | P1 | Done | The local-profile rules are enforced — P1/P2 needs no JWT, accounts, or cloud credentials; the hosted-profile half of the FR is unbuilt and tracked as API-04. | @raka | None | 2026-09-15 |
| P1-BASE | § 5 | FastAPI local transport baseline (health/config/start/progress/result/cancel/retry) | P1 | Done | `surface_api_controller.py`; 43 tests pass at `b8a624d`. | @raka | None | 2026-09-15 |
| P1-01 | FR-002 | Complete API contract: `/inspect`, output download + `/output/meta`, `{error:{code,message,stage}}` envelope | P1 | Done | Merged as `61072a3` (PR #51, 2026-09-14): API tests went from 7 to 43, CI green. | @raka | None | 2026-09-14 |
| API-01 | § 3 | PRD promises "REST and WebSocket endpoints"; the FRD makes transport an implementer's choice with no push contract | P1 | Refinement | `PRD.md:279`, `PRD.md:283` and `PRD.md:404` vs FRD § 3; PRD outranks the FRD, so either the PRD drops the WebSocket promise for P1 or an event contract has to be written; nothing in the module streams today. | @raka | None | 2026-09-15 |
| API-02 | FR-007 | `list_runs` has no route | P1 | Deferred | FR-007 says "may", the controller keeps no run history, and it is not required for deploy; revisit if the dashboard needs history — was `P1-RUNS` in the old master backlog. | Unassigned | None | 2026-09-15 |
| API-03 | § 5 | `upload` has no route in the local profile | P3 | Deferred | The contract table marks upload "Not required" locally because input is a filesystem path; upload is a hosted-profile operation. | Unassigned | API-04 | 2026-09-15 |
| API-04 | FR-008 | Hosted profile (auth, tenancy, queue, tenant-scoped output) is entirely unbuilt | P3 | Deferred | P3 scope; `packages/client`'s `P3-SAAS` depends on it. | Unassigned | None | 2026-09-15 |

## Blockers

API-01 — PRD WebSocket promise vs FRD § 3 transport choice — @raka must decide which document moves before any transport work starts.

## Dependencies

The P2 dashboard consumes this module's local profile and needs nothing further from it (`P1-BASE`, `P1-01` Done); `packages/client` P3 depends on `API-04`.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 43 functional tests green at `b8a624d`, up from 7 before PR #51. |
| Type gate | Ready | API is not in the CI mypy scope (root `WS-03`). |
| Scenario evidence | Ready | The FRD declares no Test Scenarios section; it declares AC-001..AC-010 (§ 9) and a Testing Strategy (§ 11), and the AC-to-test mapping is not written down anywhere — that is what "individually evidenced" still lacks here. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

| ID | FRD Ref | Item | Reason |
|---|---|---|---|
| API-02 | FR-007 | `list_runs` route | FRD marks it "may"; no run history exists; not required for deploy. |
| API-03 | § 5 | `upload` route | Hosted-profile operation, P3; local input is a filesystem path. |
| API-04 | FR-008 | Hosted profile (auth, tenancy, queue, tenant-scoped output) | P3 scope, gated behind P2 sign-off. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-14 | P1-01 merged (PR #51, `61072a3`) — local contract complete, 43 tests | @raka |
| 2026-09-15 | Backlog decentralized out of root FRDs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | 43 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | API-01 recorded as an open PRD/FRD contradiction awaiting a decision | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done rows | @raka |
