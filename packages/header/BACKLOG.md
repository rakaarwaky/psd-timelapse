# Feature Backlog: Web UI header

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [ARCHITECTURE.md](../../ARCHITECTURE.md)

State: Spec (design-only PR-1); implementation pending PR-2/PR-3
Last Updated: 2026-11-09

## Progress Overview

Done: Header surface source files created (design-only). `{DS-HEADER-001}` through `{DS-HEADER-008}` spec recorded in DESIGN.md.

Blocked: route wiring (PR-2) and tests (PR-3) not started.

## Backlog Status

### DS-HEADER-001

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                                                    | Owner | Dependencies                                         | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------------------------------------------- | ----- | ---------------------------------------------------- | ---------- |
| DS-HEADER-001  | DESIGN.md  | Surface shell and layout (root section, header, title, count badge)        | P1       | Spec  | `packages/header/src/surface_header_menu_component.tsx` created; shell `HeaderMenu`, brand badge, capsule nav, user | @raka | `packages/shared/common/styles.css` tokens           | 2026-11-09 |

### DS-HEADER-002

| ID             | DESIGN Ref | Work Item                                                                                | Priority | State | Actual Condition                                                                                          | Owner | Dependencies                                    | Updated    |
| -------------- | ---------- | ---------------------------------------------------------------------------------------- | -------- | ----- | --------------------------------------------------------------------------------------------------------- | ----- | ----------------------------------------------- | ---------- |
| DS-HEADER-002  | DESIGN.md  | Shared hero surface (tag badge, headline, subhead, dual CTA, metrics bar)                | P1       | Spec  | `packages/header/src/surface_header_menu_hero_view.tsx` created; `HeaderMenuHero` present                 | @raka | `packages/shared/src/utility_homepage_cta.ts`   | 2026-11-09 |

### DS-HEADER-003

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                                               | Owner | Dependencies   | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | -------------------------------------------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-HEADER-003  | DESIGN.md  | Props interface (`HeaderMenuProps`: brand, navLinks, queueCount, onSettings) | P1       | Spec  | `HeaderMenuProps` defined; Taxonomy VOs only                                                                   | @raka | DS-HEADER-001    | 2026-11-09 |

### DS-HEADER-004

| ID             | DESIGN Ref | Work Item                                                                                              | Priority | State | Actual Condition                                                                                    | Owner | Dependencies                                    | Updated    |
| -------------- | ---------- | ------------------------------------------------------------------------------------------------------ | -------- | ----- | --------------------------------------------------------------------------------------------------- | ----- | ----------------------------------------------- | ---------- |
| DS-HEADER-004  | DESIGN.md  | Responsive breakpoints (Compact/Mobile <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px)      | P1       | Spec  | Breakpoints declared in DESIGN.md; grid 1/2/3 cols                                                | @raka | `--pt-breakpoint-*` tokens in shared styles.css | 2026-11-09 |

### DS-HEADER-005

| ID             | DESIGN Ref | Work Item                                 | Priority | State | Actual Condition                                                               | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ----------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ---------------- | ---------- |
| DS-HEADER-005  | DESIGN.md  | States — empty / loading / error / loaded | P1       | Spec  | `HeaderEmpty`, `HeaderLoading`, `HeaderError`, loaded path all prop-driven     | @raka | DS-HEADER-001    | 2026-11-09 |

### DS-HEADER-006

| ID             | DESIGN Ref | Work Item                                                                                | Priority | State | Actual Condition                                                                             | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ---------------------------------------------------------------------------------------- | -------- | ----- | -------------------------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-HEADER-006  | DESIGN.md  | CTA style utility (`ctaStyle`): pure utility, variant "white" or "subtle"                | P1       | Spec  | `ctaStyle` imported from `packages/shared/src/utility_homepage_cta.ts`                      | @raka | DS-HEADER-002    | 2026-11-09 |

### DS-HEADER-007

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                              | Owner | Dependencies   | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | --------------------------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-HEADER-007  | DESIGN.md  | Header menu actions: settings, user profile, mobile menu toggle            | P1       | Spec  | `HeaderMenuProps.onSettings`, `HeaderMenuProps.user` present                                  | @raka | DS-HEADER-001    | 2026-11-09 |

### DS-HEADER-008

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                 | Owner | Dependencies                        | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ----------------------------------- | ---------- |
| DS-HEADER-008  | DESIGN.md  | Token map (+ import boundary: AES201 row 13 / AES406)                      | P1       | Spec  | `--pt-*` tokens from shared styles; contract/agent/capabilities never imported | @raka | `packages/shared/common/styles.css` | 2026-11-09 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
