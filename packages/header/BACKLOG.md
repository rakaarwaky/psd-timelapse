# Feature Backlog: Web UI header

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-12-06

## Progress Overview

State: Done — HeaderMenu + HeaderMenuHero are shared across all pages and covered by direct component tests. The header profile chip was replaced with the `.pt-header-login` glass Log in / Log out pill (`user` prop retained for backward compatibility only). Package tests green.
Blocked: None.

## Backlog Status

### DS-HEADER-001

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                                                    | Owner | Dependencies                                         | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------------------------------------------- | ----- | ---------------------------------------------------- | ---------- |
| DS-HEADER-001  | DESIGN.md  | Surface shell and layout (root section, header, title, count badge)        | P1       | Done  | `packages/header/src/surface_header_menu_component.tsx` created; shell `HeaderMenu`, brand badge, capsule nav, user | @raka | `packages/shared/common/styles.css` tokens           | 2026-11-24 |

### DS-HEADER-002

| ID             | DESIGN Ref | Work Item                                                                                | Priority | State | Actual Condition                                                                                          | Owner | Dependencies                                    | Updated    |
| -------------- | ---------- | ---------------------------------------------------------------------------------------- | -------- | ----- | --------------------------------------------------------------------------------------------------------- | ----- | ----------------------------------------------- | ---------- |
| DS-HEADER-002  | DESIGN.md  | Shared hero surface (tag badge, headline, subhead, dual CTA, metrics bar)                | P1       | Done  | `packages/header/src/surface_header_menu_hero_view.tsx` created; `HeaderMenuHero` present                 | @raka | `packages/shared/src/common/utility_shared_cta.ts`   | 2026-11-24 |

### DS-HEADER-003

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                                               | Owner | Dependencies   | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | -------------------------------------------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-HEADER-003  | DESIGN.md  | Props interface (`HeaderMenuProps`: brand, navLinks, queueCount)             | P1       | Done  | `HeaderMenuProps` defined; Taxonomy VOs only                                                                   | @raka | DS-HEADER-001    | 2026-11-24 |

### DS-HEADER-004

| ID             | DESIGN Ref | Work Item                                                                                              | Priority | State | Actual Condition                                                                                    | Owner | Dependencies                                    | Updated    |
| -------------- | ---------- | ------------------------------------------------------------------------------------------------------ | -------- | ----- | --------------------------------------------------------------------------------------------------- | ----- | ----------------------------------------------- | ---------- |
| DS-HEADER-004  | DESIGN.md  | Responsive breakpoints (Compact/Mobile <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px)      | P1       | Done  | Breakpoints declared in DESIGN.md; grid 1/2/3 cols                                                | @raka | `--pt-breakpoint-*` tokens in shared styles.css | 2026-11-24 |

### DS-HEADER-005

| ID             | DESIGN Ref | Work Item                                 | Priority | State | Actual Condition                                                               | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ----------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ---------------- | ---------- |
| DS-HEADER-005  | DESIGN.md  | States — empty / loading / error / loaded | P1       | Pending | Header is always-loaded; state surfaces not implemented (see issue HDR-S3-001) | @raka | DS-HEADER-001    | 2026-11-26 |

### DS-HEADER-006

| ID             | DESIGN Ref | Work Item                                                                                | Priority | State | Actual Condition                                                                             | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ---------------------------------------------------------------------------------------- | -------- | ----- | -------------------------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-HEADER-006  | DESIGN.md  | CTA style utility (`ctaStyle`): pure utility, variant "white" or "subtle"                | P1       | Done  | `ctaStyle` imported from `packages/shared/src/common/utility_shared_cta.ts`                      | @raka | DS-HEADER-002    | 2026-11-24 |

### DS-HEADER-007

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                              | Owner | Dependencies   | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | --------------------------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-HEADER-007  | DESIGN.md  | Header menu actions: glass Log in / Log out pill, mobile menu toggle       | P1       | Done  | `.pt-header-login` glass pill renders Log in / Log out via `isLoggedIn`/`onAuthAction`; `user` prop retained unused for compatibility; optional `onMenuToggle` renders toggle with `aria-expanded` | @raka | DS-HEADER-001    | 2026-12-06 |

### DS-HEADER-008

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                 | Owner | Dependencies                        | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ----------------------------------- | ---------- |
| DS-HEADER-008  | DESIGN.md  | Token map (+ import boundary: AES201 row 13 / AES406)                      | P1       | Done  | `--pt-*` tokens from shared styles; contract/agent/capabilities never imported | @raka | `packages/shared/common/styles.css` | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
