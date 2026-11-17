# DESIGN — Header Surface

## Design Overview

The header surface is a shared glass navigation bar rendered across all 4 pages (Homepage, Studio, Queue, Gallery). It provides brand identity, capsule navigation with active pill + queue badge, settings icon, and user profile chip. All presentation uses the shared dark glassmorphism token layer (`--pt-*` tokens) defined in `packages/shared/src/common/styles.css`.

The design derives from the reference UI at `/home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/timelapse_studio_ui_overhaul/code.html`: fixed top bar, brand mark with icon badge, capsule nav links, queue notification badge, settings button, and user avatar + name chip.

## Design Requirements

- **DR-1: Shared glass header.** Fixed glass bar at top of viewport with brand, capsule nav, settings, and user chip.
- **DR-2: Brand.** Icon badge + brand name text link.
- **DR-3: Capsule nav.** Active pill styling + queue badge on the Queue link.
- **DR-4: Settings + user.** Settings icon button + user profile chip (name, plan, initials).
- **DR-5: Mobile menu.** Slide-out navigation for small viewports.
- **DR-6: AES role and suffix mapping.** File stems `layer_concern_role.ext`, layer prefix `surface`, concern `header`, roles use AES surface suffixes (`component`, `view`).
- **DR-7: Import boundary compliance.** Header surfaces import only design tokens and utility modules — never agent/controller/command/entry.
- **DR-8: AES orphan compliance.** Every surface file imported by root entry point.
- **DR-9: Accessibility.** ARIA labels/roles on nav links, keyboard-navigable buttons, `prefers-reduced-motion` honored.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |