# DESIGN — Queue Surface

> Visual and interaction contract for `packages/queue/src/surface_queue_component.tsx`.
> Audience: designers, surface engineers, TUI developers.
> Condition: [PRD.md](../../PRD.md) + [ARCHITECTURE.md](../../ARCHITECTURE.md) + [AGENTS.md](../../AGENTS.md)
> Scope: `packages/queue/` — passive `surface:component` render queue (active / queued / completed).

## Design Overview

The queue surface is a passive React surface rendering a render queue: an Active Processing section, a Queued items list, and a Completed items grid, plus an Add PSD upload action and serial enqueue/auto-promotion controls. It consumes Taxonomy view-model VOs (`RunHandle`, `ProgressSnapshot`, `DashboardSnapshot`) through props only — no business logic, no domain calls, no contract imports (AES406). Visual decisions resolve to shared `--pt-*` design tokens (Inter + JetBrains Mono typography, glassmorphism surfaces) defined in `packages/shared`.

## Design Requirements

This design surface is passive and spec-only in PR-1: design requirements are declared as FR-QUEUE-* headings in FRD.md and tracked as BACKLOG entries in BACKLOG.md. No design-level DS-IDs are declared here.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Product scope, source of truth | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | AES 7-layer architecture, import matrix | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
