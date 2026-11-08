# Feature Backlog: Web UI errors

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done (local); hosted rows spec-only
Last Updated: 2026-09-17

## Progress Overview

Done: FR-ERRORS-006 (structured error panel) shipped and green. `{FR-ERRORS-006}` spec recorded.
Blocked: None.

## Backlog Status

### FR-ERRORS-006

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-ERRORS-006 | FR-ERRORS-006 | Error and log display | P2 | Done | `errors/tests/integration_errors_panel.test.tsx` green in the 49-test run; API error codes are consumed per the shared § 4 error-envelope contract (the file was `tests/errors.test.tsx` in the pre-move paths, green at `b8a624d`, 2026-09-15). | @raka | None | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
