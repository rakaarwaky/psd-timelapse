# Feature Backlog: Web UI shared

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Last Updated: 2026-09-17

## Current Condition

- Done: the local web UI is green — 11 test files / 49 tests pass and `npm run build` → OK.
- Done: `P2-02` re-walk closed; evidence now lives under `packages/` (`packages/*/tests/`, `packages/tests/`).
- Done: `CLIENT-01` closed — the hosted route table in [FRD.md](FRD.md) § 4.2 rewritten without `/api/v1`, aligned with modules/api/FRD.md § 5.1.
- Blocked: none locally; the hosted table is spec-only until `API-04` lands.
- Next Action: No open items for local profile.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| DASH-FR-001 | FR-S1 | Dashboard shell and local API status | P2 | Done | `tests/status.test.tsx` green in 49-test vitest run | Unassigned | modules/api | 2026-09-15 |
| DASH-FR-002 | FR-S1 | Input selection and inspection | P2 | Done | `tests/inspect.test.tsx` green in 49-test run | Unassigned | modules/api | 2026-09-15 |
| DASH-FR-003 | FR-S1 | Basic output configuration | P2 | Done | `tests/config.test.tsx` green in 49-test run | Unassigned | modules/api | 2026-09-15 |
| DASH-FR-004 | FR-S1 | Start one render | P2 | Done | `run/tests/integration_start.test.tsx` green in 49-test run | Unassigned | modules/api | 2026-09-15 |

### P3 Posture

The hosted table (FRD § 4.2) is spec-only until `API-04` lands.

## Blockers

None locally; hosted route table depends on `API-04` in modules/api.

## Dependencies

- modules/api `API-04` (hosted profile) must build before hosted route table becomes functional.
- Python API local profile (`psd-api` service on `127.0.0.1:8000`).

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| DESIGN | Visual and interaction contract | N/A |
