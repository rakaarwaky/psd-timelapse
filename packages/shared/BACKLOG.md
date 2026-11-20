# Feature Backlog: client shared contracts

DATA: [DATA.md](DATA.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
State: In Progress
Last Updated: 2026-11-20

## Progress Overview

Done: `DT-SHARED-001` through `DT-SHARED-005` — taxonomy VOs, request/response payloads, error classes, transport constants, subsystem protocols, aggregate contract, and stateless URL/parser utilities are implemented and type-checked. `DT-PSD-001` through `DT-PSD-005` — PSD domain value objects, aggregate dispatch envelope, requests/responses, error taxonomy/constants, and subsystem protocols — are registered and planned.
Blocked: none.
Next Action: Implement PR-2 parser utility + validate capability (gated on Open Question 1 parser strategy).

## Backlog Status

### DT-SHARED-001

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-001 | DATA.md | Wire VOs for health and config | P1 | Done | Implemented | @raka | None | 2026-11-18 |

### DT-SHARED-002

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-002 | DATA.md | Wire VOs for inspect and render | P1 | Done | Implemented | @raka | None | 2026-11-18 |

### DT-SHARED-003

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-003 | DATA.md | Wire VOs for progress and lifecycle | P1 | Done | Implemented | @raka | None | 2026-11-18 |

### DT-SHARED-004

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-004 | DATA.md | Wire VOs for output and errors | P1 | Done | Implemented | @raka | None | 2026-11-18 |

### DT-SHARED-005

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-SHARED-005 | DATA.md | Error taxonomy and transport constants | P1 | Done | Implemented | @raka | None | 2026-11-18 |

### DT-PSD-001

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-PSD-001 | DATA.md | PSD domain value objects | P1 | Planned | Registered in DATA.md | @raka | None | 2026-11-20 |

### DT-PSD-002

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-PSD-002 | DATA.md | PSD aggregate dispatch envelope | P1 | Planned | Registered in DATA.md | @raka | DT-PSD-001 | 2026-11-20 |

### DT-PSD-003

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-PSD-003 | DATA.md | PSD requests and responses | P1 | Planned | Registered in DATA.md | @raka | DT-PSD-002 | 2026-11-20 |

### DT-PSD-004

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-PSD-004 | DATA.md | PSD error taxonomy and constants | P1 | Planned | Registered in DATA.md | @raka | DT-PSD-001 | 2026-11-20 |

### DT-PSD-005

| ID | Data Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|----------|-----------|----------|-------|------------------|-------|--------------|---------|
| DT-PSD-005 | DATA.md | PSD subsystem protocols | P1 | Planned | Registered in DATA.md | @raka | DT-PSD-002 | 2026-11-20 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| DATA | Wire VOs and domain data model | [DATA.md](DATA.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |