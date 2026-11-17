# DESIGN — Shell Layout Surface

> Visual and interaction contract for `packages/shell/src/surface_shell_layout.tsx`.
> Audience: designers, surface engineers, TUI developers.
> Condition: [PRD.md](../../PRD.md) + [ARCHITECTURE.md](../../ARCHITECTURE.md) + [AGENTS.md](../../AGENTS.md)
> Scope: `packages/shell/` — passive `surface:layout` outer frame for all app pages.

## Design Overview

The shell surface is a passive React layout that composes the shared
application frame: header, optional hero, main content, and footer. It
receives each rendered section as a ReactNode slot; it imports no section
surface and carries no business logic (AES406 passive).

PSD Timelapse converts PSD layer trees into MP4 renders through a sequential
pipeline (Scripting → Animator → Compositor → Renderer). The Web UI is
organized as vertical feature units under `packages/`: `shared/`, `shell/`,
`input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`.

**Current state.** The shell unit is scaffolded with `surface_shell_layout.tsx`
but is not yet consumed by `root_web_main_entry.ts`. The 3 app pages (queue,
gallery, studio) duplicate the `div.pt-app-page` + `HeaderMenu` + `Footer`
boilerplate in their route branches.

**Pain points.** Every app page repeats the same header/footer wiring. Adding
a shared chrome change (e.g. a new nav link, a status indicator) requires
editing 3+ route branches.

**Proposed solution.** Create `packages/shell/` as a surface-dominated feature
unit with `src/surface_shell_layout.tsx` (passive `layout` role), a `tests/`
tree, and the standard doc trio (`FRD.md`, `BACKLOG.md`, `DESIGN.md`). The
shell surface is passive: it receives header, hero, content, and footer
ReactNode slots purely through props, renders the glassmorphism frame, and
translates no user gestures — it holds zero logic (AES406). It wires into the
root entry through a `@shell` Vite alias + tsconfig path. The shell wraps the
3 app pages (queue, gallery, studio); the homepage keeps its own
`HomepagePageLayout` which already serves as the homepage shell.

Visual decisions resolve to shared `--pt-*` design tokens (Inter + JetBrains
Mono typography, glassmorphism surfaces) defined in
`packages/shared/common/styles.css`.

## Design Requirements

This design surface is passive and spec-only in PR-1: design requirements are
declared as FR-SHELL-* headings in FRD.md and tracked as BACKLOG entries in
BACKLOG.md. No design-level DS-IDs are declared here.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Product scope, source of truth | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | AES layer model and import matrix | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
