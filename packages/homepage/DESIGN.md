# DESIGN — Homepage Surface

## Design Overview

The homepage landing surface is a passive React surface presenting the Timelapse Studio marketing landing page. It renders hero copy, a features grid, a showcase reel, workflow steps, a call-to-action banner, and a footer. All presentation uses the shared dark glassmorphism token layer (`--pt-*` tokens and `.pt-glass*` classes) defined in `packages/shared/common/styles.css`.

This design adds a new local-profile feature unit `packages/homepage/` that owns the marketing landing surface derived from the reference glassmorphism HTML at `/home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/timelapse_studio_landing_page/code.html`. The reference contains Header/Nav, Hero (CTA + metrics), Features grid (3 cards), Showcase grid (3 video cards), Workflow (3 steps), CTA section, and Footer, rendered on dark carbon surfaces (#080b10 base) with Inter + JetBrains Mono, Material Symbols icons, glass cards with `backdrop-blur`, white/primary CTAs, 44px touch targets, and a 4px/8px micro-grid.

This is **design only**: component contracts, token maps, layout blueprints, import-boundary compliance, test mapping, and a PR plan. No component source code beyond TypeScript interface/type sketches is produced.

## Design Requirements

The homepage surface must satisfy the following requirements:

- **DR-1: Passive landing surface.** The surface renders hero content, a studio canvas mockup, a feature grid, a showcase reel, workflow steps, a call-to-action banner, and a footer. All presentation binds to the shared `--pt-*` design tokens.
- **DR-2: Header and navigation.** A fixed glass header with brand, capsule nav, queue badge, user profile, and CTAs.
- **DR-3: Hero view.** Tag badge, headline with accent segment, subhead, dual CTA, and metrics pill bar.
- **DR-4: Features grid.** Three feature cards (icon, title, body, foot label/value) arranged in a responsive grid.
- **DR-5: Showcase grid.** Three video-card showcases (image, duration badge, layer badge, title, author, preview link).
- **DR-6: Workflow steps.** Three numbered workflow steps: Upload PSD → Order Layers → Render & Export.
- **DR-7: Call-to-action section.** Final CTA section routing to the dashboard.
- **DR-8: Footer.** Status label, quick links, and copyright.
- **DR-9: AES role and suffix mapping.** Every file stem is `layer_concern_role.ext`, all-lowercase, ≥3 underscore-separated words. Layer prefix is `surface` for all files. Concern is `homepage`. Roles use AES-allowed surface suffixes (`component`, `view`, `layout`, `router`, `store`).
- **DR-10: Import boundary compliance.** Design tokens live in `packages/shared/common/styles.css`. Router and store import only taxonomy/utility/contract(aggregate). Component/view/layout import taxonomy/utility/contract(aggregate) plus other component/view/layout surfaces, but never hook/store/router/page/controller/command/entry.
- **DR-11: Composition direction.** Bottom-up via `React.ReactNode` slots in `surface_homepage_page_layout`; passive surfaces never import each other across forbidden roles, so there are no cycles and no orphan surfaces.
- **DR-12: Breakpoints.** Compact <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px, implemented via `--pt-breakpoint-*` CSS custom properties.
- **DR-13: AES orphan compliance.** Every surface file is imported by at least one consumer (root entry or parent surface).
- **DR-14: Accessibility.** 44px touch targets, ARIA labels/roles on sections, keyboard-navigable buttons, `prefers-reduced-motion` honored.
- **DR-15: Test coverage.** Test files live in `packages/homepage/tests/`, flat and prefixed (`contract_`, `unit_`, `integration_`, `smoke_`, `e2e_`, `acceptance_`), each surface file mapped to at least one test file.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
