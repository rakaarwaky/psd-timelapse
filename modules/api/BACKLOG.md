# BACKLOG — Web API Transport

Real condition of `modules/api`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P1 internal local transport; P2 Admin Dashboard consumer; P3 hosted SaaS extension.

Last verified: `develop @ ba8a4f1`, 2026-09-15 — `pytest modules/api -q` →
**43 passed in 1.98s**.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| P1-BASE — FastAPI local transport baseline (health/config/start/progress/result/cancel/retry) | ✅ Done | `surface_api_controller.py`; suite green |
| P1-01 — complete API contract: `/inspect`, output download + `/output/meta`, `{error:{code,message,stage}}` envelope | ✅ Merged | PR #51 → `61072a3`; 43 API tests (up from 7); CI green. Route assertions pinned to `app.openapi()["paths"]` after a FastAPI-version fragility surfaced in CI |
| Local error codes incl. `CANCELED_BY_CALLER` | ✅ Done | FRD §8; consumed verbatim by [packages/dashboard/PRD.md](../../packages/dashboard/PRD.md) §4 |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| API-01 | PRD says the P1 API exposes "REST and WebSocket endpoints"; the FRD makes transport an implementer's choice with no push contract | ⬜ Blocked on decision | `PRD.md:279`, `PRD.md:283`, `PRD.md:404` vs [FRD § 3](FRD.md). PRD wins, so either the PRD drops the WebSocket promise for P1 or an event contract has to be written. Nothing in the module streams today |
| API-02 | `list_runs` (FRD FR-007) has no route | ❄️ Deferred | FRD marks it "may"; the controller keeps no run history. Not required for deploy. Revisit if the dashboard needs history — was `P1-RUNS` in the old master backlog |
| API-03 | `upload` has no route in the local profile | ❄️ Deferred | Hosted-profile operation, P3. Local input is a filesystem path, so the local profile does not need it |
| API-04 | Hosted profile (auth, tenancy, queue, tenant-scoped output) is entirely unbuilt | ❄️ Deferred | P3 scope; see [packages/client/BACKLOG.md](../../packages/client/BACKLOG.md) |

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section; it declares Acceptance Criteria AC-001
through AC-010 and a Testing Strategy. AC coverage per test is not written down anywhere
yet — that mapping is what the Status policy means by "individually evidenced".
