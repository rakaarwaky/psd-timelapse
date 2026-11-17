# DESIGN — Footer Surface

## Design Overview

The footer surface is a shared site footer rendered on the homepage and other pages. It provides system status label, quick links (Docs, Status, Community), and copyright text. All presentation uses the shared dark glassmorphism token layer (`--pt-*` tokens) defined in `packages/shared/src/common/styles.css`.

The design derives from the reference UI: dark surface footer with muted text labels, link list, and copyright line at bottom of viewport.

## Design Requirements

- **DR-1: Shared glass footer.** Bottom footer surface with status label, quick links, and copyright.
- **DR-2: Status label.** "System Status" label with optional status dot.
- **DR-3: Quick links.** Link list (Docs, Status, Community).
- **DR-4: Copyright.** Copyright text line.
- **DR-5: AES role and suffix mapping.** File stems `layer_concern_role.ext`, layer prefix `surface`, concern `footer`, roles use AES surface suffixes (`component`).
- **DR-6: Import boundary compliance.** Footer surfaces import only design tokens — never agent/controller/command/entry.
- **DR-7: AES orphan compliance.** Every surface file imported by root entry point.
- **DR-8: Accessibility.** ARIA labels on sections, keyboard-navigable links, `prefers-reduced-motion` honored.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |