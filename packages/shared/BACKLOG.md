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

### DT-SHARED-001

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-001 | DATA.md | Wire VOs for health and config | P1 | Done | Implemented and green | @raka | None | 2026-09-15 |

### DT-SHARED-002

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-002 | DATA.md | Wire VOs for inspect and start | P1 | Done | Implemented and green | @raka | None | 2026-09-15 |

### DT-SHARED-003

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-003 | DATA.md | Wire VOs for run and progress | P1 | Done | Implemented and green | @raka | None | 2026-09-15 |

### DT-SHARED-004

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-004 | DATA.md | Wire VOs for result and lifecycle | P1 | Done | Implemented and green | @raka | None | 2026-09-15 |

### DT-SHARED-005

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-005 | DATA.md | Wire VOs for errors and terminal state | P1 | Done | Implemented and green | @raka | None | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
| DATA | Wire VOs and domain data model | [DATA.md](DATA.md) |
