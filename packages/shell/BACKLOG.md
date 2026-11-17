# Feature Backlog: Web UI shell layout

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Implemented (scaffold complete, wired into root entry)
Last Updated: 2026-11-18

## Progress Overview

Done: ShellLayout passive layout surface + unit tests + barrel export.
Blocked: None.

## Backlog Status

### FR-SHELL-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-SHELL-001 | FR-SHELL-001 | Scaffold shell package with layout surface + tests | P2 | Done | `packages/shell/src/surface_shell_layout.tsx` + `index.ts` + `tests/unit_shell_layout.test.tsx` | @raka | None | 2026-11-18 |
| FR-SHELL-002 | FR-SHELL-002 | Wire ShellLayout into root_web_main_entry.ts for queue/gallery/studio pages | P2 | Done | QueueRoot, GalleryRoot, StudioRoot use ShellLayout wrapper | @raka | FR-SHELL-001 | 2026-11-18 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
