# Feature Backlog: Web UI shared

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Last Updated: 2026-09-17

## Progress Overview

Done: the local web UI is green — 11 test files / 49 tests pass and `npm run build` → OK. `{FR-SHARED-001}` spec recorded.
Done: `P2-02` re-walk closed; evidence now lives under `packages/` (`packages/*/tests/`, `packages/tests/`).
Done: `CLIENT-01` closed — the hosted route table in [FRD.md](FRD.md) § 4.2 rewritten without `/api/v1`, aligned with modules/api/FRD.md § 5.1.
Blocked: none locally; the hosted table is spec-only until `API-04` lands.
Next Action: No open items for local profile.

## Backlog Status

### FR-SHARED-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-SHARED-001 | FR-SHARED-001 | Typed wire VOs and read-only state hook | P2 | Done | `tests/state.test.tsx` green in 49-test run | Unassigned | modules/api | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
| DATA | Wire VOs and domain data model | [DATA.md](DATA.md) |
