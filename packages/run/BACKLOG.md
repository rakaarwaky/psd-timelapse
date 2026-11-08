# Feature Backlog: Web UI run

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Last Updated: 2026-09-17

## Progress Overview

Done: FR-RUN-004 / FR-RUN-007 / FR-RUN-009 local halves shipped and green. `{FR-RUN-004}` `{FR-RUN-007}` `{FR-RUN-009}` specs recorded.
Blocked: none locally; hosted cancel/retry are spec-only pending `API-04`.

## Backlog Status

### FR-RUN-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-RUN-004 | FR-RUN-004 | Start one render | P2 | Done | `run/tests/integration_start.test.tsx` green in the 49-test run (the file was `run/tests/integration_start.test.tsx` under `packages/dashboard` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |

### FR-RUN-007

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-RUN-007 | FR-RUN-007 | Cancel active render | P2 | Done | `run/tests/integration_cancel.test.tsx` green in the 49-test run (pre-move paths as of that commit). | @raka | None | 2026-09-17 |

### FR-RUN-009

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-RUN-009 | FR-RUN-009 | Retry after terminal state | P2 | Done | `run/tests/integration_retry.test.tsx` green in the 49-test run (pre-move paths as of that commit). | @raka | None | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
