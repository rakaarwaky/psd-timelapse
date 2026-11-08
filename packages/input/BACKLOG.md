# Feature Backlog: Web UI input

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-09-17

## Progress Overview

Done: FR-INPUT-002 (select/inspect one local PSD) shipped and green. `{FR-INPUT-002}` spec recorded.
Blocked: None.

## Backlog Status

### FR-INPUT-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-INPUT-002 | FR-INPUT-002 | Input selection and inspection | P2 | Done | `input/tests/integration_input_psd.test.tsx` green in the 49-test run (the file was `tests/inspect.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
