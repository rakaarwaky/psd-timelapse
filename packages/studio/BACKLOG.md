# Feature Backlog: Web UI studio

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: In Progress
Last Updated: 2026-11-08

## Progress Overview

Done: None yet (PR-1 scaffolding in progress).
Blocked: None.

## Backlog Status

### FR-STUDIO-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| FR-STUDIO-001 | FR-STUDIO-001 | Studio landing surface | P1 | In Progress | `packages/studio/` member scaffolding created (FRD.md, DESIGN.md, BACKLOG.md); shared `--pt-*` dark glassmorphism tokens appended to `packages/shared/common/styles.css`; no surface source yet (PR-2). | @raka | None | 2026-11-08 |

### PR-1 scaffolding items (studio member)

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| STUDIO-001 | FR-STUDIO-001 | Append `--pt-*` dark design tokens + `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated`/`.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` to `packages/shared/common/styles.css` | P1 | Done | Appended within existing `:root` block following existing convention; no `--studio-*` local tokens added (AES305). | @raka | None | 2026-11-08 |
| STUDIO-002 | FR-STUDIO-001 | Create `packages/studio/FRD.md` (feature spec, FR-STUDIO-* IDs) | P1 | Done | FRD.md created with FR-STUDIO-001, public interface, reference table. | @raka | None | 2026-11-08 |
| STUDIO-003 | FR-STUDIO-001 | Create `packages/studio/DESIGN.md` (copy studio surface section from merged design doc) | P1 | Done | DESIGN.md created from section 4 of merged 4-surface design doc. | @raka | STUDIO-002 | 2026-11-08 |
| STUDIO-004 | FR-STUDIO-001 | Create `packages/studio/BACKLOG.md` (nine-column task tracking table) | P1 | Done | BACKLOG.md created with ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated schema. | @raka | STUDIO-002 | 2026-11-08 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
