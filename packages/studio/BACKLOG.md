# BACKLOG — Web UI studio

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

State: In Progress
Last Updated: 2026-11-09

## Progress Overview

Studio landing surface scaffolding complete (FRD.md, DESIGN.md, BACKLOG.md). Shared `--pt-*` dark glassmorphism tokens added to `packages/shared/common/styles.css`. No surface source yet (PR-2).

## Backlog Status

### DS-STUDIO-001

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-STUDIO-001 | DESIGN.md | Passive landing surface | P1 | In Progress | `packages/studio/` member scaffolding created (FRD.md, DESIGN.md, BACKLOG.md); shared `--pt-*` dark glassmorphism tokens appended to `packages/shared/common/styles.css`; no surface source yet (PR-2). | @raka | None | 2026-11-09 |

### DS-STUDIO-002

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-STUDIO-002 | DESIGN.md | Surface folder purity | P1 | In Progress | `packages/studio/src/` holds only `surface_*` files per AES703; no contract/capability/agent imports. | @raka | None | 2026-11-09 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
