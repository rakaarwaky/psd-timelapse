# BACKLOG — CLI

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-09-18

## Progress Overview

Done: FR-CLI-001..FR-CLI-007 shipped and green — `pytest modules/cli -q` → 89 passed at `898bb94` (2026-09-18). Nothing open in this module.

## Backlog Status

### FR-CLI-001: Parse and validate arguments

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_cli_entrypoint.py` and `integration_cli.py` green inside the 89-test run at `898bb94`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-CLI-002: Render entrypoint

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Green inside the 89-test run; SIGINT/SIGTERM cancels an active render, joins the non-daemon worker, releases its request id (`22d5626`). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-CLI-003: Inspect PSD

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_cli_debug_command.py` green inside the 89-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-CLI-004: Manifest generation

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_cli_entrypoint.py` green inside the 89-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-CLI-005: Debug mockup frame

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_cli_debug_command.py` green inside the 89-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-CLI-006: Debug UI shell frame

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_cli_debug_command.py` green inside the 89-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-CLI-007: Success-payload key sets + alias `-j` stderr notice

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | WP-04 pinned the success-payload key sets and the alias `-j` stderr notice at `45a1696`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| DESIGN.md | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
