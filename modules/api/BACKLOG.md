# BACKLOG — Web API Transport

FRD: [FRD](FRD.md)
Tier: P1
State: ⬜ Open
Next action: Decide API-01 — PRD WebSocket promise vs FRD transport-choice — before any transport work starts.
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/api -q` → 43 passed

Real condition of `modules/api`. Nothing here is a requirement, and nothing in
the FRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P1 internal local transport; P2 Admin Dashboard consumer; P3 hosted SaaS extension.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| P1-BASE | — | FastAPI local transport baseline (health/config/start/progress/result/cancel/retry) | P1 | ✅ Done | `surface_api_controller.py`; 43 tests pass at `62d1bf0` | — |
| P1-01 | — | complete API contract: `/inspect`, output download + `/output/meta`, `{error:{code,message,stage}}` envelope | P1 | ✅ Done | merged as PR #51 → `61072a3`; 43 API tests (up from 7); CI green. Route assertions pinned to `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI | — |
| — | — | Local error codes incl. `CANCELED_BY_CALLER` | P1 | ✅ Done | FRD §8; consumed verbatim by [packages/dashboard/PRD.md](../../packages/dashboard/PRD.md) §4 | — |
| API-01 | — | PRD says the P1 API exposes "REST and WebSocket endpoints"; the FRD makes transport an implementer's choice with no push contract | P1 | 📌 Decision | `PRD.md:279`, `PRD.md:283`, `PRD.md:404` vs [FRD § 3](FRD.md). PRD wins, so either the PRD drops the WebSocket promise for P1 or an event contract has to be written. Nothing in the module streams today | — |
| API-02 | FR-007 | `list_runs` has no route | P1 | ❄️ Deferred | FRD marks it "may"; the controller keeps no run history. Not required for deploy. Revisit if the dashboard needs history — was `P1-RUNS` in the old master backlog | — |
| API-03 | — | `upload` has no route in the local profile | P3 | ❄️ Deferred | Hosted-profile operation, P3. Local input is a filesystem path, so the local profile does not need it | — |
| API-04 | — | Hosted profile (auth, tenancy, queue, tenant-scoped output) is entirely unbuilt | P3 | ❄️ Deferred | P3 scope; see [packages/client/BACKLOG.md](../../packages/client/BACKLOG.md) | — |

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section; it declares Acceptance Criteria AC-001
through AC-010 and a Testing Strategy. AC coverage per test is not written down anywhere
yet — that mapping is what the Status policy means by "individually evidenced".
