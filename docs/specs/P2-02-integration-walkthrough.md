# SPEC — P2-02: Dashboard ↔ API Integration & Release Walkthrough

**Priority:** P2 (verification task)
**Task ID:** P2-02
**Depends on:** P1-01, P2-01 merged to develop

## Objective

Prove the whole deployed surface works end to end: real `psd-api` process + real
System controller + real fixture render, driven by the built dashboard's API
contract — no mocks.

## Deliverables

1. `packages/dashboard/tests-integration/api-contract.test.ts` (or a Python
   integration test `modules/api/tests/integration_api_real_pipeline.py` —
   prefer Python if it keeps CI simpler) that:
   - boots `ApiContainer` in-process (uvicorn/`TestClient`) with real System controller,
   - `POST /api/inspect` on `fixtures/sycan-pants.psd` → valid summary,
   - `POST /api/renders` → poll progress to COMPLETED (bounded time),
   - `GET /api/renders/{id}/output` → downloads bytes; ffprobe asserts h264/1080x1920,
   - second concurrent start → 409 `ACTIVE_JOB_CONFLICT` envelope,
   - cancel mid-run → `CANCELLED` terminal state + structured state.
   - marked `@integration`-style (slow), excluded from the default unit run.
2. Manual walkthrough checklist executed once, results pasted into the PR body
   (start→progress→download from the built SPA against a running `psd-api`).

## Acceptance criteria

- Integration test passes locally AND in CI (fast unit jobs unchanged; the slow
  test runs in its own CI job with the EGL/GL apt deps).
- Walkthrough executed; every step's outcome recorded (pass or documented gap).
- Any AC-001..AC-010 failures from `packages/dashboard/PRD.md §6` are filed as
  P1/P2 backlog items in `docs/BACKLOG.md` before this task can close.

## Validation

```bash
.venv/bin/python -m pytest modules/api -q -m integration   # or npm test in dashboard
```
