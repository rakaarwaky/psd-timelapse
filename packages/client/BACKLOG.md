# Feature Backlog: SaaS Web Client

FRD: [FRD.md](FRD.md)

Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)

State: In Progress

Last Updated: 2026-09-17

## Progress Overview

Done: FR-CLIENT-001 (API connection and status), FR-CLIENT-002 (dashboard orchestration), FR-CLIENT-003 (error handling and signal conversion) extracted from shell.

Blocked: None.

Next Action: Wire upload and tenant surfaces when P3 opens.

## Backlog Status

### FR-CLIENT-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-CLIENT-001 | FR-CLIENT-001 | API connection and status | P2 | Done | `capabilities_shell_api_client.ts` implements API connection, health check, and status queries. | @raka | None | 2026-09-17 |

### FR-CLIENT-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-CLIENT-002 | FR-CLIENT-002 | Dashboard orchestration | P2 | Done | `agent_dashboard_orchestrator.ts` coordinates local render runs, inputs, and state aggregation. | @raka | None | 2026-09-17 |

### FR-CLIENT-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-CLIENT-003 | FR-CLIENT-003 | Error handling and signal conversion | P2 | Done | `capabilities_error_handling.ts` maps HTTP errors and network failures to UI error signals. | @raka | None | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|---|---|---|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
