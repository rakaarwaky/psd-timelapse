# PSD Timelapse — Master Backlog (P0–P3)

> Single source of truth for orchestrator-tracked work. Status is **verified**, not
> self-reported: every "done" item below was confirmed by a green test/build the
> orchestrator ran. Updated by the Lead Orchestrator each iteration.

Last verified: develop @ 61072a3 — **469 module tests pass, ruff clean** (orchestrator re-ran).

## Definition of "deployment ready" (target v1.0)

- All P0 done. ✅
- All P1 features done + verified (API contract, CLI JSON automation). 🔄 API done, CLI in flight
- P2 local dashboard done + verified (the main remaining gap). 🔄
- P3 explicitly documented as deferred/optional. ✅ (recorded here)
- Tests pass, build works, lint clean, no known critical bugs. ✅ (backend today)
- README / ARCHITECTURE / BACKLOG / TESTING / DEPLOYMENT docs complete. 🔄

---

## P0 — Critical / core pipeline  → COMPLETE ✅

| ID | Title | Status | Evidence |
|----|-------|--------|----------|
| P0-CORE | PSD→Scripting→Animator→Compositor→Renderer→MP4 CLI pipeline | ✅ Done | 469 tests pass on develop; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` passes |
| P0-CTRL | Sequential one-job controller (conflict/cancel/retry) | ✅ Done | `unit_system_controller.py` green |
| P0-XDG | XDG Base Directory compliance | ✅ Done | released `release/2026-09-10-xdg` → main |
| P0-CURSOR | Interaction overlay cursor/brush tracking fixes (PR #44–47) | ✅ Done | merged to develop, CI green |
| **P0-48** | Drag cursor must ride the projected design center (spawn-and-wait artifact, PM video) | ✅ **Resolved** | Was an OPEN CONFLICTING PR whose gates failed 41× on develop. Orchestrator reconciled the single import hunk, audited #48's test edits (no goalpost-moving), 433/433 green on merge branch → **merged cd0e397**. |

No open P0. Any new crash/corruption found is escalated to P0 immediately.

## P1 — Core for deployability

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| P1-BASE | FastAPI local transport baseline (health/config/start/progress/result/cancel/retry) | ✅ Done | `surface_api_controller.py` |
| **P1-01** | **Complete API contract**: FR-002 `/inspect`, FR-006 output **download** + `/output/meta`, structured error envelope `{error:{code,message,stage}}` | ✅ **Merged** (PR #51 → 61072a3) | 43 API tests (was 7); CI green; orchestrator-reviewed. Route assertions pinned to `app.openapi()["paths"]` after a FastAPI-version fragility was caught in CI. |
| **P1-02** | **CLI JSON diagnostics**: machine-readable error envelope for `-j`/`job` failures + `docs/cli-automation.md` + regression tests | 🔨 In flight (worktree `p1-cli`) | Verified: happy-path JSON already deterministic; gap was prose errors on failure. Envelope implemented by worker; finish-run adding tests + lint + debris cleanup. |
| ~~P1-RUNS~~ | ~~GET /runs list (FR-007)~~ | ❄️ Deferred | FRD marks it "may"; orchestrator keeps no run history. NOT required for deploy. Revisit in P2 if dashboard needs history. |

## P2 — Admin web dashboard

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| **P2-01** | Scaffold local TypeScript dashboard (Vite) consuming P1 API: status, input, config, start/cancel/retry, progress, errors, output download | ⏳ Queued | depends on P1-01 API contract |
| **P2-02** | Dashboard → API integration test + local run walkthrough (AC-001..AC-010 in `packages/dashboard/PRD.md`) | ⏳ Queued | depends on P2-01 |

## P3 — Polish / docs / optional

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| **P3-01** | Fix `ruff` import-sort (2 × I001) — lint gate clean | 🔨 In progress | worktree `p3-lint` |
| **P3-02** | Docs: this BACKLOG, DEPLOYMENT guide, TESTING refresh, PRD roadmap status | ✅ Writing | worktree `p3-docs` |
| P3-SAAS | Hosted SaaS multi-user, accounts, queue, public API | ❄️ Deferred | PRD defers to post-P2; out of scope for v1.0. Documented as optional. |

---

## Parallelism plan

Worktree per task branch (one branch per task). Merge to `develop` only after the
orchestrator re-runs the task's verification commands and reads the diff.

- `p3/fix-lint-imports`   → P3-01 (independent, fast)
- `p1/complete-api-contract` → P1-01 (depends on nothing new)
- `p3/docs-backlog-deploy` → P3-02 (docs, independent)
- (next) `p1/cli-json-determinism` → P1-02
- (next) `p2/dashboard-scaffold` → P2-01 after P1-01 merges

## Risk register

- **Risk:** P1-01 changes error shape → could break the 7 existing API unit tests.
  **Mitigation:** brief requires updating tests in the same change; orchestrator runs `pytest modules/api`.
- **Risk:** P2 dashboard is a large surface. **Mitigation:** spec locks scope to AC-001..AC-010 only; no auth/cloud.
