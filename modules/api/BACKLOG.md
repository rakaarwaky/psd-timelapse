# Feature Backlog: Web API Transport

FRD: [FRD.md](FRD.md)
State: Refinement
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: FR-001..FR-006 and the local-profile half of FR-008 shipped and green — `pytest modules/api -q` → 72 passed at `0db31fc` (2026-09-15); the P1 contract half (`/inspect`, output download, `/output/meta`, error envelope) merged as `61072a3` (PR #51, 2026-09-14). WP-01 hardened the same surface at `0db31fc`: CORS no longer carries a wildcard, an `output_path` is confined to the managed directories and handed on resolved, every route carries a typed response model, `GET /openapi.json` publishes the contract, `GET /api/renders/{run_id}/view` answers one polled run view, and one request id correlates log, evidence, and error envelope.
- In Progress: None
- Blocked: None — the module has no work started, pending the API-01 spec decision.
- Next Action: Decide API-01 — PRD WebSocket promise vs FRD § 3 transport choice. The REST half is now a published OpenAPI contract, so the decision is only about the push stream.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| API-FR-001 | FR-001 | Shared operation contract | P1 | Done | One delegate-only controller (`surface_api_controller.py`) serves every operation; 72 tests green at `0db31fc`. Every route declares a `response_model` and its error statuses, and `GET /openapi.json` is the machine-readable promise (`unit_api_local_surface.py::test_openapi_json_is_served_with_the_documented_routes`, `::test_openapi_documents_a_typed_body_for_every_json_success`). | @raka | None | 2026-09-15 |
| API-FR-002 | FR-002 | Inspect or validate input | P1 | Done | `tests/unit_api_inspect.py` green inside the 72-test run at `0db31fc`. | @raka | None | 2026-09-15 |
| API-FR-003 | FR-003 | Start one render | P1 | Done | The start route is exercised by `unit_api_controller.py` inside the 72-test run; `unit_api_local_surface.py` adds the rejected directory, non-`.mp4`, escaping-symlink, and 409-not-400 answers for its `output_path`. | @raka | None | 2026-09-15 |
| API-FR-004 | FR-004 | Read state and progress | P1 | Done | State/progress routes are exercised by `unit_api_controller.py` and `unit_api_container.py`. `GET /api/renders/{run_id}/view` adds one polled view over the same contract, returning `run_id`, `stage`, `progress`, `output_path` (null until a completed artifact exists) and `error` (null until the run stopped with one); four tests in `unit_api_local_surface.py` pin those five fields and the 400/404 answers. | @raka | None | 2026-09-15 |
| API-FR-005 | FR-005 | Cancel one render | P1 | Done | Cancel route green; `CANCELED_BY_CALLER` is the exact FRD § 8 code string, consumed verbatim by [packages/dashboard/PRD.md](../../packages/dashboard/PRD.md) § 4. | @raka | None | 2026-09-15 |
| API-FR-006 | FR-006 | Retrieve output metadata | P1 | Done | `tests/unit_api_output.py` green; `/output/meta` and the download route are asserted against `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI. Status semantics are now explicit and typed (`0db31fc`): `200` on `/output/meta` always reports availability, `409` on `/output` means the run ended without an artifact (FAILED/CANCELLED), `404` means unknown run or a completed file that has since been deleted, and the download answers `FileResponse` with `video/mp4`. | @raka | None | 2026-09-15 |
| API-FR-008 | FR-008 | Profile and security enforcement | P1 | Done | The local-profile rules are enforced — P1/P2 needs no JWT, accounts, or cloud credentials. Hardened at `0db31fc` and asserted in `unit_api_local_surface.py`: `allow_origins` no longer carries `"*"` (loopback matches `LOOPBACK_ORIGIN_REGEX` for `localhost`, `127/8` and `[::1]` on any port, `PSD_API_CORS_ORIGINS` only appends explicit origins and a `*` entry is dropped); a requested `output_path` is rejected with `400` when it is a directory, is not `.mp4`, or resolves outside the configured output/workspace directories and the XDG data dir unless `PSD_TL_ALLOW_ANY_OUTPUT=1`, and an accepted path travels to the encoder resolved so the checked location is the deleted location; `root_api_main_entry.py` refuses a non-loopback `PSD_API_HOST` unless `PSD_TIMELAPSE_HOSTED=1` and validates `PSD_API_PORT` to exit 2; a raw exception message is only echoed while the process is loopback-bound. The hosted-profile half of the FR (auth, tenancy, queue) is unbuilt and tracked as API-04. | @raka | None | 2026-09-15 |
| P1-BASE | § 5 | FastAPI local transport baseline (health/config/start/progress/result/cancel/retry) | P1 | Done | `surface_api_controller.py`; 43 tests pass at `b8a624d`. | @raka | None | 2026-09-15 |
| P1-01 | FR-002 | Complete API contract: `/inspect`, output download + `/output/meta`, `{error:{code,message,stage}}` envelope | P1 | Done | Merged as `61072a3` (PR #51, 2026-09-14): API tests went from 7 to 43, CI green. | @raka | None | 2026-09-14 |
| API-01 | § 3 | PRD promises "REST and WebSocket endpoints"; the FRD makes transport an implementer's choice with no push contract | P1 | Refinement | `PRD.md:279`, `PRD.md:283` and `PRD.md:404` vs FRD § 3; PRD outranks the FRD, so either the PRD drops the WebSocket promise for P1 or an event contract has to be written; nothing in the module streams today. `0db31fc` narrowed the REST half only: the served `OpenAPI` schema is now the stable contract a stream would extend, so the open decision is unchanged and still @raka's. | @raka | None | 2026-09-15 |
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
| Tests | Done | 72 functional tests green at `0db31fc`, up from 43 at `b8a624d` and 7 before PR #51. The `security` job's bandit step reports zero findings on the same tree (root `WS-12`). |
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
| 2026-09-15 | WP-01 local surface hardening (`0db31fc`): loopback CORS with no wildcard, resolved-path output confinement with explicit 400s, typed response models plus `/openapi.json`, the `/view` run view, hosted-profile error gating, shared request id, and a bind guard in the API entry; 72 tests green | @raka |
