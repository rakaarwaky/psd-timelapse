# DESIGN — Queue Surface

> Visual and interaction contract for `packages/queue/src/surface_queue_component.tsx`.
> Audience: designers, surface engineers, TUI developers.
> Condition: [PRD.md](../../PRD.md) + [ARCHITECTURE.md](../../ARCHITECTURE.md) + [AGENTS.md](../../AGENTS.md)
> Scope: `packages/queue/` — passive `surface:component` render queue (active / queued / completed).

## Design Overview

The queue surface is a passive React surface rendering a render queue: an Active Processing section, a Queued items list, and a Completed items grid. It consumes Taxonomy view-model VOs (`RunHandle`, `ProgressSnapshot`, `DashboardSnapshot`) through props only — no business logic, no domain calls, no contract imports.

PSD Timelapse converts PSD layer trees into MP4 renders through a sequential pipeline (Scripting → Animator → Compositor → Renderer). The Web UI is organized as vertical feature units under `packages/`: `shared/`, `shell/`, `input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`. There is no render-queue surface yet.

**Current state.** The web UI surfaces are task panels (`input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`) plus the dashboard shell (`shell/`). None render a multi-item render queue with active/queued/completed sections. `packages/queue/` does not exist; there is no `FRD.md`, `BACKLOG.md`, `DESIGN.md`, or `src/surface_queue_component.tsx`. The root Vite entry (`packages/root_web_main_entry.ts`) mounts the dashboard `App` directly; there is no queue route, no queue package, and no `@queue` alias.

**Pain points.** Operators have no single surface showing active + queued + completed renders together; state is scattered across `run/` (start), `progress/` (bar), `output/` (download). The reference glassmorphism queue design exists only as static HTML; there is no React surface contract, token map, or AES-governed component inventory to implement it against.

**Proposed solution.** Create `packages/queue/` as a surface-dominated feature unit with `src/surface_queue_component.tsx` (passive `component` role), a `tests/` tree, and the standard doc trio (`FRD.md`, `BACKLOG.md`, `DESIGN.md`). The queue surface is passive: it receives queue state (active run, queued items, completed items) and action callbacks purely through props, renders the glassmorphism UI, and translates user gestures into architectural action callbacks — no business logic, no orchestration (AES406). It wires into the shell/layout via the `React.ReactNode` slot pattern already used by `surface_shell_layout.tsx`, and into root entries through a `@queue` Vite alias + tsconfig path. Because PRD `PR-PSD-005` enforces one active render at a time and no backend queue or multi-job list API exists before PR-2, the surface explicitly scopes itself to render empty/placeholder queued/completed lists until a backend queue exists (Issue 1).

Visual decisions resolve to shared `--pt-*` design tokens (Inter + JetBrains Mono typography, glassmorphism surfaces) defined in `packages/shared/common/styles.css`.

## Design Requirements

This design surface is passive and spec-only in PR-1: design requirements are declared as FR-QUEUE-* headings in FRD.md and tracked as BACKLOG entries in BACKLOG.md. No design-level DS-IDs are declared here.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Product scope, source of truth | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | AES 7-layer architecture, import matrix | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
