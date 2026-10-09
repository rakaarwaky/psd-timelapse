# Feature Backlog: Web API Transport

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Ready
Health: On Track
Last Updated: 2026-09-16

## Current Condition

- Done: FR-001..FR-006 and the local-profile half of FR-008 shipped and green — `pytest modules/api -q` → 72 passed at `0db31fc` (2026-09-15); the P1 contract half (`/inspect`, output download, `/output/meta`, error envelope) merged as `61072a3` (PR #51, 2026-09-14). WP-01 hardened the same surface at `0db31fc`: CORS no longer carries a wildcard, an `output_path` is confined to the managed directories and handed on resolved, every route carries a typed response model, `GET /openapi.json` publishes the contract, `GET /api/renders/{run_id}/view` answers one polled run view, and one request id correlates log, evidence, and error envelope. The FRD § 3.1 push stream is built at `2c6bae8` (plan item 4.2): `GET /api/renders/{run_id}/events` fans the controller's `progress_callback` out as a `StreamingResponse` over the `state`/`progress`/`terminal` contract, mounted in `surface_api_controller.py`; `pytest modules/api -q` → 75 passed re-run on this branch tip.
- In Progress: None
- Blocked: None
- Next Action: Close the remaining Release-Readiness gap — AC-to-test mapping for § 9. The type gate landed at `c418256` (new `mypy-api.ini`, `modules/api/src` + `root_api_main_entry.py` in the Lint job); the transport and the stream are no longer open work.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| API-FR-001 | FR-001 | Shared operation contract | P1 | Done | One delegate-only controller (`surface_api_controller.py`) serves every operation; 72 tests green at `0db31fc`. Every route declares a `response_model` and its error statuses, and `GET /openapi.json` is the machine-readable promise (`unit_api_local_surface.py::test_openapi_json_is_served_with_the_documented_routes`, `::test_openapi_documents_a_typed_body_for_every_json_success`). | @raka | None | 2026-09-15 |
| API-FR-002 | FR-002 | Inspect or validate input | P1 | Done | `tests/unit_api_inspect.py` green inside the 72-test run at `0db31fc`. | @raka | None | 2026-09-15 |
| API-FR-003 | FR-003 | Start one render | P1 | Done | The start route is exercised by `unit_api_controller.py` inside the 72-test run; `unit_api_local_surface.py` adds the rejected directory, non-`.mp4`, escaping-symlink, and 409-not-400 answers for its `output_path`. | @raka | None | 2026-09-15 |
| API-FR-004 | FR-004 | Read state and progress | P1 | Done | State/progress routes are exercised by `unit_api_controller.py` and `unit_api_container.py`. `GET /api/renders/{run_id}/view` adds one polled view over the same contract, returning `run_id`, `stage`, `progress`, `output_path` (null until a completed artifact exists) and `error` (null until the run stopped with one); four tests in `unit_api_local_surface.py` pin those five fields and the 400/404 answers. | @raka | None | 2026-09-15 |
| API-FR-005 | FR-005 | Cancel one render | P1 | Done | Cancel route green; `CANCELED_BY_CALLER` is the exact FRD § 8 code string, consumed verbatim by [packages/run/FRD.md](../../packages/run/FRD.md) § 4. | @raka | None | 2026-09-15 |
| API-FR-006 | FR-006 | Retrieve output metadata | P1 | Done | `tests/unit_api_output.py` green; `/output/meta` and the download route are asserted against `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI. Status semantics are now explicit and typed (`0db31fc`): `200` on `/output/meta` always reports availability, `409` on `/output` means the run ended without an artifact (FAILED/CANCELLED), `404` means unknown run or a completed file that has since been deleted, and the download answers `FileResponse` with `video/mp4`. | @raka | None | 2026-09-15 |
| API-FR-008 | FR-008 | Profile and security enforcement | P1 | Done | The local-profile rules are enforced — P1/P2 needs no JWT, accounts, or cloud credentials. Hardened at `0db31fc` and asserted in `unit_api_local_surface.py`: `allow_origins` no longer carries `"*"` (loopback matches `LOOPBACK_ORIGIN_REGEX` for `localhost`, `127/8` and `[::1]` on any port, `PSD_API_CORS_ORIGINS` only appends explicit origins and a `*` entry is dropped); a requested `output_path` is rejected with `400` when it is a directory, is not `.mp4`, or resolves outside the configured output/workspace directories and the XDG data dir unless `PSD_TL_ALLOW_ANY_OUTPUT=1`, and an accepted path travels to the encoder resolved so the checked location is the deleted location; `root_api_main_entry.py` refuses a non-loopback `PSD_API_HOST` unless `PSD_TIMELAPSE_HOSTED=1` and validates `PSD_API_PORT` to exit 2; a raw exception message is only echoed while the process is loopback-bound. The hosted-profile half of the FR (auth, tenancy, queue) is unbuilt and tracked as API-04. | @raka | None | 2026-09-15 |
| P1-BASE | § 5 | FastAPI local transport baseline (health/config/start/progress/result/cancel/retry) | P1 | Done | `surface_api_controller.py`; 43 tests pass at `b8a624d`. | @raka | None | 2026-09-15 |
| P1-01 | FR-002 | Complete API contract: `/inspect`, output download + `/output/meta`, `{error:{code,message,stage}}` envelope | P1 | Done | Merged as `61072a3` (PR #51, 2026-09-14): API tests went from 7 to 43, CI green. | @raka | None | 2026-09-14 |
| API-01 | § 3.1 | Progress push stream: decide the transport, author the event contract, then build the route | P1 | Done | Decided and specced by owner decision 3 (2026-09-15) and plan item 4.1: `PRD.md` § 7, P1.1 and § 11 now read "REST endpoints with server-sent progress streaming" and the word WebSocket is gone; FRD § 3 fixes the transport, § 3.1 defines `state`/`progress`/`terminal` events, one stream per `run_id`, `Last-Event-ID` reconnect, and the `terminal` event closing the stream; § 5.1 states the `/api` prefix. The route is built at `2c6bae8` (plan item 4.2). The contracted `state` event, however, was **declared but never emitted** until `a060f58` (X-P1): `_frames` yielded only `progress`/`terminal`. It now emits `state` at stream open, re-emits it on `Last-Event-ID` reconnect, and emits the terminal `state` for FAILED/CANCELLED runs; `unit_api_events.py` pins the `state → progress* → terminal` order, monotonic unique frame ids, the exact three-field `state` payload (`run_id`/`state`/`stage` with `stage` null once terminal), and the FAILED/CANCELLED terminal cases verbatim. FRD § 3.1 pins that three-field schema. `pytest modules/api -q` → 81 passed. | @raka | None | 2026-09-16 |
| API-02 | FR-007 | `list_runs` has no route | P1 | Deferred | FR-007 says "may", the controller keeps no run history, and it is not required for deploy; revisit if the web UI needs history — was `P1-RUNS` in the old master backlog. | Unassigned | None | 2026-09-15 |
| API-03 | § 5 | `upload` has no route in the local profile | P3 | Deferred | The contract table marks upload "Not required" locally because input is a filesystem path; upload is a hosted-profile operation. | Unassigned | API-04 | 2026-09-15 |
| API-04 | FR-008 | Hosted profile (auth, tenancy, queue, tenant-scoped output) is entirely unbuilt | P3 | Deferred | P3 scope; the `packages/` spec-only units `auth tenant upload jobs` (`P3-SAAS`) depend on it; hosted routes drop the `/api/v1` version segment, closing `CLIENT-01`. | Unassigned | None | 2026-09-15 |

## Blockers

None. The transport question that held this module is decided and built: owner decision 3 (2026-09-15) chose server-sent events, PRD.md and FRD § 3 say so, FRD § 3.1 carries the event contract, and the `GET /api/renders/{run_id}/events` route shipped at `2c6bae8`.

## Dependencies

The P2 web UI feature units under `packages/` consume this module's local profile and need nothing further from it (`P1-BASE`, `P1-01` Done); the spec-only P3 units `auth tenant upload jobs` depend on `API-04`.

### Acceptance-criteria → test mapping

Each acceptance criterion in [FRD.md](FRD.md) § 9 is evidenced by the named tests in `modules/api/tests/`. The hosted-profile criteria are unbuilt and tracked as `API-04` (Deferred).

| AC | Evidenced by |
|---|---|
| AC-001 delegate to one backend per profile | `unit_api_container.py::test_container_wires_real_system_and_scripting_aggregates`, `::test_all_contract_routes_are_registered` |
| AC-002 second start cannot create a second render | `unit_api_controller.py::test_api_rejects_second_active_render`, `::test_api_conflict_envelope_carries_stage`; `unit_api_local_surface.py::test_in_use_output_path_answers_409_not_400` |
| AC-003 local progress mirrors System state | `unit_api_controller.py::test_api_progress_and_result_after_slow_run`; `unit_api_local_surface.py::test_run_view_reports_the_five_documented_fields` |
| AC-004 cancel reaches backend and exposes state | `unit_api_controller.py::test_api_progress_and_result_after_slow_run` (asserts the polled state is `cancelled`) |
| AC-005 completed output available locally | `unit_api_output.py::test_output_download_completed_run_streams_mp4`, `::test_output_meta_for_completed_run_reports_size` |
| AC-006 no JWT/rate-limit/cloud/public contract for local | `unit_api_container.py::test_api_container_boots_without_error` (local profile boots with no auth surface); `unit_api_local_surface.py::test_cors_never_installs_a_wildcard` (stays loopback-bound) |
| AC-007 hosted auth + tenant scoping | Not tested — hosted profile unbuilt, tracked as `API-04` |
| AC-008 hosted tenant isolation | Not tested — hosted profile unbuilt, tracked as `API-04` |
| AC-009 hosted queued status | Not tested — hosted profile unbuilt, tracked as `API-04` |
| AC-010 API does not duplicate lower-layer logic | `unit_api_container.py::test_container_wires_real_system_and_scripting_aggregates` (the API composes real aggregates rather than reimplementing them); delegate-only controller paths in `unit_api_controller.py` |
| AC-011 one stream: `state`/`progress`/closing `terminal` + reconnect re-emit | `unit_api_events.py::test_events_stream_orders_state_then_progress_then_terminal`, `::test_event_ids_increase_monotonically_across_the_stream`, `::test_reconnect_re_emits_state_without_replaying_progress`, `::test_terminal_failed_and_cancelled_arrive_verbatim` (added in `a060f58`) |

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 81 functional tests green on this branch tip (`pytest modules/api -q`), up from 75 after the X-P1 event tests (`a060f58`) and from 72 at `0db31fc`. The `security` job's bandit step reports zero findings (root `WS-12`). |
| Type gate | Done | New `mypy-api.ini` (compositor model: `follow_imports=silent`, `python_version=3.14`) plus `mypy --config-file mypy-api.ini modules/api/src modules/root_api_main_entry.py` in the `ci.yml` Lint job as of root `WS-03` closure at `c418256`. |
| Scenario evidence | Done | AC-001..AC-011 (§ 9) are mapped to the tests that evidence each in the [Acceptance-criteria → test mapping](#acceptance-criteria--test-mapping) section above; the hosted-profile AC-007..AC-009 are explicitly not-tested (`API-04`). The AC→test mapping this row previously said was "not written down anywhere" now exists, and AC-011 is no longer drifted (the `state` event it names is actually emitted since `a060f58`). |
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
| 2026-09-16 | API-01 spec half closed by plan items 4.1/4.3/4.7/4.10: PRD.md says "server-sent progress streaming" with no WebSocket wording; FRD § 3 fixes the transport, § 3.1 authors the `state`/`progress`/`terminal` contract, § 5 adds per-operation profile availability, § 5.1 states the `/api` prefix with the local route table, § 8 records the deliberate CLI/API envelope split | @raka |
| 2026-09-16 | X-P1 (`a060f58`): the contracted SSE `state` event was declared in FRD § 3.1 but never emitted — `_frames` yielded only `progress`/`terminal`. Now emits `state` at stream open, re-emits on `Last-Event-ID` reconnect, and emits terminal `state` for FAILED/CANCELLED; FRD § 3.1 pins the three-field `state` schema; `unit_api_events.py` rewritten to assert `state → progress* → terminal` order, unique monotonic ids, and the terminal cases; api suite 75 → 81 green | @raka |
| 2026-09-16 | X-T4: added an AC→test mapping (AC-001..AC-011 → named tests) so "individually evidenced" is finally written down; closed the AC-010→AC-011 drift; marked Scenario evidence Done; refreshed the stale 72-test count to 81 at the branch tip | @raka |
| 2026-09-16 | Merged-plan `X-A1` reached this module's surface: `surface_api_controller.py` resolves the app logger through the stdlib manager (`logging.getLogger(LOGGER_NAME)`) now that the `get_logger()` accessor has left the taxonomy layer (ARCHITECTURE.md § 12), so the `unhandled-api-error` record is written by the same `psd_timelapse` logger to the same rotating file with the same format. One deliberate content change on a line the move had to touch: `exc_info=True` became `exc_info=exc`, because ruff LOG014 forbids the boolean outside an exception handler's scope and the handler here is called from a FastAPI exception hook — the rendered record now carries the real traceback instead of `NoneType: None`. `unit_api_local_surface.py` retargeted to the module-level `_LOGGER`, same claim | @raka |

## Scenario Evidence

{...}
