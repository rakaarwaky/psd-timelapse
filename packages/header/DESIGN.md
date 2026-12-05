# DESIGN — Web UI header

## Design Overview

The header surface is a passive React surface (`surface_header_menu_component.tsx` + `surface_header_menu_hero_view.tsx`) under `packages/header/src/`. It renders a shared glass header used by all 4 pages (Home, Studio, Queue, Gallery) plus a reusable hero section. All data flows through props (passive, no business logic). Consumes `--pt-*` tokens via shared `styles.css`.

## Design Requirements

### DS-HEADER-001: Surface shell and layout

| Variant      | Use case                                         | Token                        | Value                                      |
| ------------ | ------------------------------------------------ | ---------------------------- | ------------------------------------------ |
| Root section | Header page outer frame, `aria-label="Site header"` | `.pt-glass pt-header`       | `--pt-background`, `--pt-on-surface`       |
| Header inner | Top bar with brand badge, nav, auth action | `.pt-header-inner`          | `--pt-surface-dim`, `--pt-outline-variant` |
| Brand badge  | Brand icon + brand name                          | `.pt-brand` / `.pt-brand-badge` | `--pt-font-headline`, `--pt-brand`     |
| Nav link     | Capsule nav item with active pill                | `.pt-nav-item`              | `--pt-surface-lowest`, hover lift          |
| Queue badge  | Item count overlay on nav link                   | `.queue-badge`              | `--pt-brand-container`, `--pt-on-brand`    |
| Login action | Glass Log in / Log out pill button               | `.pt-header-login`          | `--pt-font-body`, `--pt-text-body`         |

### DS-HEADER-002: Hero section

| Variant   | Use case                              | Token                               | Value                             |
| --------- | ------------------------------------- | ----------------------------------- | --------------------------------- |
| Hero      | Featured hero with tag, headline, CTA | `.pt-hero`                          | `--pt-radius-lg`, glass surface   |
| Hero copy | Content column wrapper                | `.pt-hero-copy`                     | layout container                  |
| Tag badge | Small label above headline            | `.pt-hero-tag`                      | `--pt-font-mono`, uppercase       |
| Headline  | Main headline with accent segment     | `.pt-hero-headline`                 | `--pt-text-headline-xl`           |
| Subhead   | Supporting text below headline        | `.pt-hero-subhead`                  | `--pt-text-body-md`               |
| CTA       | Primary / secondary action buttons    | `.pt-hero-ctas .pt-btn`             | `onClick` callback                |
| Metrics   | Value + label row                     | `.pt-hero-metrics .pt-hero-metric`  | `--pt-font-mono`, `--pt-text-dim` |

### DS-HEADER-003: Props interface

| Variant         | Use case                         | Token                                 | Value                               |
| --------------- | -------------------------------- | ------------------------------------- | ----------------------------------- |
| brandName       | Brand name text                  | `HeaderMenuProps.brandName`           | `string`, required                  |
| brandIcon       | Brand icon material symbol       | `HeaderMenuProps.brandIcon`           | `string`, required                  |
| queueCount      | Number of items in queue         | `HeaderMenuProps.queueCount`          | `number`, default 0                 |
| navLinks        | Navigation link list             | `HeaderMenuProps.navLinks`            | `NavLink[]`, required               |
| isMobileMenuOpen | Mobile menu open flag           | `HeaderMenuProps.isMobileMenuOpen`    | `boolean`, required (parent-owned)  |
| user            | Deprecated backward-compat prop  | `HeaderMenuProps.user`                | `UserProfile or null` (unused in render) |
| activePage      | Active page identifier           | `HeaderMenuProps.activePage`          | `string or undefined`               |
| isLoggedIn      | Auth state for Log in / Log out  | `HeaderMenuProps.isLoggedIn`          | `boolean or undefined`              |
| onAuthAction    | Auth pill click callback         | `HeaderMenuProps.onAuthAction`        | `() => void or undefined`           |

The parent owns `isMobileMenuOpen`; the component renders a toggle control (with `aria-expanded`) when `onMenuToggle` is supplied.

### DS-HEADER-004: Responsive breakpoints

| Variant          | Use case                              | Token                            | Value           |
| ---------------- | ------------------------------------- | -------------------------------- | --------------- |
| Compact / Mobile | `< 1024px`, mobile menu, single col   | `--pt-breakpoint-compact`        | `< 1024px`      |
| Field Laptop     | `1024–1439px`, grid 2 cols            | `--pt-breakpoint-field-laptop`   | `1024px–1439px` |
| Studio Desktop   | `>= 1440px`, grid 3 cols              | `--pt-breakpoint-studio-desktop` | `>= 1440px`     |

### DS-HEADER-005: States — empty / loading / error / loaded

| Variant | Use case                    | Token                                              | Value                           |
| ------- | --------------------------- | -------------------------------------------------- | --------------------------------- |
| Empty   | No header items             | `.header__empty pt-glass-card`, `role="status"`   | muted text, hint                  |
| Loading | Skeleton + spinner          | `.header__loading pt-glass-card`, `role="status"` | muted text                        |
| Error   | Error code/message + retry  | `.header__error pt-glass-card`, `role="alert"`    | `--pt-error`, `<code>` for code   |
| Loaded  | Header rendered normally    | `.header` shell + nav                              | all tokens above                  |

> Note: the header is a passive, always-loaded surface with no async data. The Empty/Loading/Error state surfaces are not implemented (see issue HDR-S3-001); the table above records the intended contract should a state surface be added later.

### DS-HEADER-006: CTA style utility

| Variant   | Use case                              | Token                               | Value                             |
| --------- | ------------------------------------- | ----------------------------------- | --------------------------------- |
| ctaStyle  | Pure utility returning style object   | `ctaStyle(variant)`                 | `{ background, color, border }`   |
| white     | White background + primary text       | `variant === "white"`               | `--pt-on-background`, `--pt-bg`   |
| subtle    | Transparent + on-surface text         | `variant === "subtle"`              | transparent, `--pt-on-surface`    |

### DS-HEADER-007: Header menu actions

| Variant   | Use case                              | Token                               | Value                             |
| --------- | ------------------------------------- | ----------------------------------- | --------------------------------- |
| Auth pill | Glass Log in / Log out action         | `HeaderMenuProps.isLoggedIn` / `onAuthAction` | `.pt-header-login` pill button |
| Mobile    | Toggle mobile menu                    | `HeaderMenuProps.isMobileMenuOpen`  | `boolean`                         |

### DS-HEADER-008: Token map

| Variant      | Use case                          | Token                                                     | Value                  |
| ------------ | --------------------------------- | --------------------------------------------------------- | ---------------------- |
| Surfaces     | Glassmorphism card layers         | `--pt-surface-lowest` … `--pt-surface-bright`             | shared `--pt-*`        |
| Brand        | Primary / secondary / tertiary    | `--pt-primary` … `--pt-tertiary-container`                | shared `--pt-*`        |
| Semantic     | Error states                      | `--pt-error` / `--pt-error-container`                     | shared `--pt-*`        |
| Strokes      | Borders and outlines              | `--pt-outline` / `--pt-outline-variant`                   | shared `--pt-*`        |
| Text         | Body and labels                   | `--pt-on-surface` … `--pt-muted`                          | shared `--pt-*`        |
| Background   | Page background                   | `--pt-background` / `--pt-on-background`                  | shared `--pt-*`        |
| Typography   | Sans + mono families              | `--pt-font-sans` / `--pt-font-mono`                       | Inter + JetBrains Mono |
| Type scale   | Headlines, body, labels, timecode | `--pt-text-headline-xl` … `--pt-text-timecode`            | shared `--pt-*`        |
| Radius       | Card and media rounding           | `--pt-radius-sm` … `--pt-radius-full`                     | shared `--pt-*`        |
| Spacing      | Gutters and space scale           | `--pt-gutter` … `--pt-space-xl`                           | shared `--pt-*`        |
| Touch target | Minimum tap target                | `--pt-touch-target`                                       | shared `--pt-*`        |
| Motion       | Durations and easing              | `--pt-duration-fast` / `--pt-duration-base` / `--pt-ease` | shared `--pt-*`        |
| Import boundary | AES201 row 13 / AES406       | Taxonomy VOs + state constants + shared styles only     | contract/agent/capabilities never imported |

Tests: `npx vitest run --config root_config_vite_entry.ts header` (Vitest + @testing-library/react on jsdom; add `--reporter=junit --outputFile=header-junit.xml` for a machine-readable report).

## Reference

| Artifact     | Purpose                                         | Link                                     |
| ------------ | ----------------------------------------------- | ---------------------------------------- |
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md)                   |
| ROADMAP      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md)           |
| BACKLOG      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md)                 |
| ARCHITECTURE | Layer model and design rules                    | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
