# DESIGN — Homepage Surface

Source: merged 4-surface design document, §7 "Homepage Surface — `packages/homepage/src/`" (design-only).

## 7. Homepage Surface — `packages/homepage/src/`

### 7.1 Overview

PSD Timelapse is a PSD → MP4 pipeline whose web UI (React 19 + Vite + TypeScript) is organized as vertical feature units under `packages/`. Existing local-profile units are `shared/`, `shell/`, `input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`; hosted-profile units (`auth/`, `tenant/`, `upload/`, `jobs/`) are spec-only (P3).

This design adds a new local-profile feature unit `packages/homepage/` that owns the marketing landing surface derived from the reference glassmorphism HTML at `/home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/timelapse_studio_landing_page/code.html`. The reference contains Header/Nav, Hero (CTA + metrics), Features grid (3 cards), Showcase grid (3 video cards), Workflow (3 steps), CTA section, and Footer, rendered on dark carbon surfaces (#080b10 base) with Inter + JetBrains Mono, Material Symbols icons, glass cards with `backdrop-blur`, white/primary CTAs, 44px touch targets, and a 4px/8px micro-grid.

This is **design only**: component contracts, token maps, layout blueprints, import-boundary compliance, test mapping, and a PR plan. No component source code beyond TypeScript interface/type sketches is produced.

### 7.2 Background & Motivation

#### Current state

The web UI surfaces are confined to the studio dashboard shell (`shell/`) and task panels (`input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`). There is no public-facing landing surface. The root Vite entry (`packages/root_web_main_entry.ts`) mounts the dashboard `App` directly into `#root`; there is no homepage route, no homepage package, and no alias for `@homepage`.

#### Pain points

- New visitors have no entry surface: the UI opens straight into the studio dashboard, which assumes a connected local API and a PSD input path.
- The reference glassmorphism design exists only as static HTML; there is no React surface contract, token map, or AES-governed component inventory to implement it against.
- AES rules (AES101–AES103 naming, AES201 import matrix, AES406 surface role, AES506 orphan, AES703 surface folder purity) are not yet applied to any homepage surface because no homepage surface exists.

#### Proposed solution

Create `packages/homepage/` as a surface-dominated feature unit with a `src/` tree of passive/utility surface files (component, view, layout, hook, store, router roles), a `tests/` tree, and the standard doc trio (`FRD.md`, `BACKLOG.md`, `README.md`) plus this `DESIGN.md`. The homepage composes into the root Vite/web entries through a new `@homepage` alias and a `surface_homepage_page_layout` layout mounted by `root_web_main_entry` behind a homepage route registered in `surface_homepage_router`.

### 7.3 Goals & Non-Goals

#### Goals

1. Deliver AES-compliant component contracts for every section of the reference landing page, each mapped to a surface role + allowed suffix.
2. Publish a glassmorphism design-token map (TS constants, utility layer) covering the user-provided color/typography/rounded/spacing palette.
3. Define a composition blueprint: homepage page layout composes sections; sections compose sub-components; slots are injected from a composition root (no passive surface imports another surface directly unless both are `component`/`view`/`layout` per AES201 row 13).
4. Wire the homepage into `root_config_vite_entry.ts` (`@homepage` alias + tsconfig paths) and `root_web_main_entry.ts` (mount behind `surface_homepage_router`).
5. Map every surface file to test prefixes (contract_/unit_/integration_/smoke_/e2e_/acceptance_) per AES103 and AES704.
6. Define three breakpoints: Studio Desktop >=1440px, Field Laptop 1024–1439px, Compact <1024px.

#### Non-Goals

- No implementation of component bodies (JSX/CSS beyond type sketches).
- No hosted-profile concerns (auth, tenant, upload, jobs) — homepage is local-profile only (P2).
- No Python API changes; homepage is static marketing content that links into existing studio routes (`#studio`, `#showcase`).
- No stateful business logic in surfaces; store/hook hold only UI presentation state (per AES404 utility and AES406 surface rules).
- No animation/cinematic motion beyond CSS transitions already implied by the reference.

### 7.4 Proposed Design

#### Package structure

```text
packages/homepage/
├── FRD.md                      # feature spec (functional requirements FR-HOMEPAGE-*)
├── BACKLOG.md                  # task tracking (FR-HOMEPAGE-* items)
├── README.md                   # unit operation + AES links
├── DESIGN.md                   # this document
├── src/
│   ├── surface_homepage_router.tsx         # router: route registration
│   ├── surface_homepage_store.ts           # store: transient UI presentation state only
│   ├── surface_homepage_page_layout.tsx    # layout: shell composing all sections via slots
│   ├── surface_homepage_header_component.tsx   # component: fixed header + nav + user
│   ├── surface_homepage_hero_view.tsx      # view: hero (tag, headline, CTA, metrics)
│   ├── surface_homepage_cta_section_component.tsx  # component: final CTA
│   ├── surface_homepage_features_layout.tsx      # layout: features grid container
│   ├── surface_homepage_feature_card_component.tsx # component: single feature card
│   ├── surface_homepage_showcase_grid_component.tsx# component: showcase grid container
│   ├── surface_homepage_showcase_card_component.tsx# component: single video card
│   ├── surface_homepage_workflow_view.tsx        # view: 3-step workflow
│   ├── surface_homepage_workflow_step_component.tsx# component: single workflow step
│   └── surface_homepage_footer_component.tsx     # component: footer
└── tests/
    ├── unit_homepage_tokens.test.ts
    ├── unit_homepage_header_component.test.tsx
    ├── unit_homepage_hero_view.test.tsx
    ├── unit_homepage_feature_card_component.test.tsx
    ├── unit_homepage_showcase_card_component.test.tsx
    ├── unit_homepage_workflow_step_component.test.tsx
    ├── unit_homepage_footer_component.test.tsx
    ├── integration_homepage_page_layout.test.tsx
    ├── integration_homepage_features.test.tsx
    ├── smoke_homepage_boot.test.tsx
    ├── integration_homepage_navigation.test.tsx
    └── acceptance_homepage_cta_flow.test.tsx
```

#### AES role & suffix mapping (AES101/102)

Every file stem is `layer_concern_role.ext`, all-lowercase, ≥3 underscore-separated words. Layer prefix is `surface` for all files here (surface-dominated folder, AES703). Concern is `homepage`. Role is the AES surface suffix.

| File | AES role | Suffix | Passive/Smart? | AES201 row |
|------|----------|--------|----------------|------------|
| `surface_homepage_router.tsx` | surface | `router` | smart surface | row 12 |
| `surface_homepage_store.ts` | surface | `store` | smart surface | row 12 |
| `surface_homepage_page_layout.tsx` | surface | `layout` | passive | row 13 |
| `surface_homepage_header_component.tsx` | surface | `component` | passive | row 13 |
| `surface_homepage_hero_view.tsx` | surface | `view` | passive | row 13 |
| `surface_homepage_cta_section_component.tsx` | surface | `component` | passive | row 13 |
| `surface_homepage_features_layout.tsx` | surface | `layout` | passive | row 13 |
| `surface_homepage_feature_card_component.tsx` | surface | `component` | passive | row 13 |
| `surface_homepage_showcase_grid_component.tsx` | surface | `component` | passive | row 13 |
| `surface_homepage_showcase_card_component.tsx` | surface | `component` | passive | row 13 |
| `surface_homepage_workflow_view.tsx` | surface | `view` | passive | row 13 |
| `surface_homepage_workflow_step_component.tsx` | surface | `component` | passive | row 13 |
| `surface_homepage_footer_component.tsx` | surface | `component` | passive | row 13 |

**Import-boundary compliance per AES201:**

- Design tokens live in `packages/shared/common/styles.css` (shared design system, `--pt-*` tokens, AES404, AES701). The CSS custom properties import nothing and are consumed by homepage surfaces via the `@shared/common` alias. Pure constants satisfy the utility-layer rule trivially (allowed = `taxonomy`; forbidden = `agent,surface,contract,capabilities,root,utility`).
- Row 12 `surface(router|store)` (`surface_homepage_router.tsx`, `surface_homepage_store.ts`): Allowed = `taxonomy,contract(aggregate),utility`. Forbidden = `agent,contract(protocol),surface(command|controller|page|entry|hook|store|action|screen|router),root`. The router and store do NOT import each other and do NOT import any surface. Router exports only route path constants (`HOMEPAGE_ROUTES`); store exports transient UI state. Root (row 10) imports both router and layout and wires them together.
- Row 13 `surface(component|view|layout)`: Allowed = `taxonomy,contract(aggregate),utility` plus other component/view/layout surfaces. Forbidden = `agent,contract,capabilities,surface(command|controller|page|entry|hook|store|action|screen|router),root`. To stay on the safe side of the row-13 matrix tension (contract(aggregate) in Allowed vs `contract` in Forbidden), homepage component/view/layout surfaces import only `taxonomy` VOs and the `--pt-*` CSS custom properties via `@shared/common` — they do NOT import any `contract_*` file or a per-feature TS token map. Data flows via props typed with taxonomy VOs; root passes any aggregate-typed data down. Passive surfaces hold no business logic (AES406 sub-check 2).

**Composition direction (bottom-up, no cycles per AES205):**
`packages/shared/common/styles.css(--pt-* tokens)` ← surface components/views/layouts ← `page_layout(layout)` ← root entry. `page_layout` receives every section as `React.ReactNode` slots and imports NO section surface. Views compose components; layouts compose views. Router and store are leaves imported only by root. Root imports `page_layout`, all section surfaces, `router`, `store`, and consumes `--pt-*` tokens via `@shared/common`, then injects rendered section nodes as slots into `page_layout`.

#### Component composition tree (Mermaid)

```mermaid
graph TD
    ROOT[root_web_main_entry.ts<br/>root layer<br/>mounts #root]
    RT[surface_homepage_router.tsx<br/>surface:router]
    ST[surface_homepage_store.ts<br/>surface:store]
    PL[surface_homepage_page_layout.tsx<br/>surface:layout<br/>slots only, no section imports]
    HDR[surface_homepage_header_component.tsx<br/>surface:component]
    HERO[surface_homepage_hero_view.tsx<br/>surface:view]
    CTA[surface_homepage_cta_section_component.tsx<br/>surface:component]
    FEAT[surface_homepage_features_layout.tsx<br/>surface:layout]
    FCARD[surface_homepage_feature_card_component.tsx<br/>surface:component]
    SHOW[surface_homepage_showcase_grid_component.tsx<br/>surface:component]
    SCARD[surface_homepage_showcase_card_component.tsx<br/>surface:component]
    WF[surface_homepage_workflow_view.tsx<br/>surface:view]
    WFSTEP[surface_homepage_workflow_step_component.tsx<br/>surface:component]
    FTR[surface_homepage_footer_component.tsx<br/>surface:component]
    TOK[packages/shared/common/styles.css<br/>--pt-* tokens<br/>utility layer]
    TX[taxonomy VOs]

    ROOT --> RT
    ROOT --> ST
    ROOT --> PL
    ROOT --> HDR
    ROOT --> HERO
    ROOT --> CTA
    ROOT --> FEAT
    ROOT --> SHOW
    ROOT --> WF
    ROOT --> FTR
    PL --> TOK
    HDR --> TOK
    HERO --> TOK
    CTA --> TOK
    FEAT --> TOK
    SHOW --> TOK
    WF --> TOK
    FTR --> TOK
    FEAT --> FCARD
    SHOW --> SCARD
    WF --> WFSTEP
    HDR --> TX
    HERO --> TX
    FEAT --> TX
    SHOW --> TX
    WF --> TX
    CTA --> TX
    FTR --> TX

    style ROOT fill:#0f141b,color:#dee2ec
    style PL fill:#252a32,color:#dee2ec
    style TOK fill:#1b2027,color:#a2c9ff
```

#### Design token map (utility layer)

File: `packages/shared/common/styles.css` (shared design system, `--pt-*` tokens). All homepage surfaces consume these CSS custom properties via the `@shared/common` alias and the `.pt-glass` / `.pt-glass-card` / `.pt-glass-elevated` glassmorphism classes. No per-feature `utility_homepage_tokens.ts` TS map is maintained — the shared CSS token layer is the single source of truth for all four web pages (homepage, studio, gallery, queue).

Token map consumed by homepage surfaces (all defined in `packages/shared/common/styles.css`):

| Token group | `--pt-*` tokens | Value |
|-------------|-----------------|-------|
| Breakpoints | `--pt-breakpoint-compact` / `--pt-breakpoint-field-laptop` / `--pt-breakpoint-studio-desktop` | 0 / 1024px / 1440px (Compact <1024 / Field Laptop 1024–1439 / Studio Desktop >=1440) |
| Surfaces | `--pt-surface-lowest` / `--pt-surface-dim` / `--pt-surface-low` / `--pt-surface-container` / `--pt-surface-high` / `--pt-surface-highest` / `--pt-surface-bright` | `#0f141b` / `#0a0d14` / `#111721` / `#1b2027` / `#252a32` / `#30353d` / `#2e3b50` |
| Brand | `--pt-primary` / `--pt-primary-container` / `--pt-on-primary` / `--pt-secondary` / `--pt-secondary-container` / `--pt-tertiary` / `--pt-tertiary-container` | `#a2c9ff` / `#58a6ff` / `#00315c` / `#d8baff` / `#5d2d9c` / `#acc7ff` / `#6fa2ff` |
| Semantic | `--pt-error` / `--pt-error-container` | `#ffb4ab` / `#93000a` |
| Strokes | `--pt-outline` / `--pt-outline-variant` | `#8b919d` / `#414752` |
| Text | `--pt-on-surface` / `--pt-on-surface-variant` / `--pt-on-surface-dim` / `--pt-muted` | `#dee2ec` / `#c0c7d4` / `#94a3b8` / `#64748b` |
| Background | `--pt-background` / `--pt-on-background` | `#0f141b` / `#dee2ec` |
| Typography | `--pt-font-sans` / `--pt-font-mono` | Inter / JetBrains Mono |
| Type scale | `--pt-text-headline-xl` / `--pt-text-headline-lg` / `--pt-text-headline-md` / `--pt-text-headline-sm` / `--pt-text-body-lg` / `--pt-text-body-md` / `--pt-text-body-sm` / `--pt-text-label-md` / `--pt-text-label-sm` / `--pt-text-code-path` / `--pt-text-timecode` | 2.5rem/1.1 / 1.875rem/1.2 / 1.5rem/1.25 / 1.25rem/1.3 / 1rem/1.6 / 0.875rem/1.5 / 0.75rem/1.5 / 0.875rem/1.4 / 0.75rem/1.4 / 0.75rem/1.5 / 0.75rem/1.5 |
| Radius | `--pt-radius-sm` / `--pt-radius` / `--pt-radius-md` / `--pt-radius-lg` / `--pt-radius-xl` / `--pt-radius-full` | 0.125rem / 0.25rem / 0.375rem / 0.5rem / 0.75rem / 9999px |
| Spacing | `--pt-gutter` / `--pt-margin` / `--pt-space-xs` / `--pt-space-sm` / `--pt-space-md` / `--pt-space-lg` / `--pt-space-xl` | 0.75rem / 1rem / 0.25rem / 0.5rem / 0.75rem / 1rem / 1.5rem |
| Touch target | `--pt-touch-target` | 44px |
| Motion | `--pt-duration-fast` / `--pt-duration-base` / `--pt-ease` | 0.2s / 0.3s / cubic-bezier(0.16, 1, 0.3, 1) |

Glassmorphism classes (used by all homepage cards and surfaces):

- `.pt-glass` — backdrop-blur glass (blur 20px, border rgba(255,255,255,0.08))
- `.pt-glass-card` — glass card (linear-gradient surface, blur 16px)
- `.pt-glass-elevated` — elevated glass (stronger shadow)

Layout helpers in `styles.css`:

- `.pt-shell` — dark shell (`--pt-surface-lowest`, `--pt-on-surface`, `--pt-font-sans`)
- `.pt-header` — fixed 4rem header (z-50, backdrop-blur)
- `.pt-main` — main content with `padding-top: 4rem` header offset
- `.pt-grid` — responsive grid (1 col / 2 col @1024px / 3 col @1440px)

Fonts: Inter (sans) + JetBrains Mono (mono), matching reference `<link>` imports; loaded via the root `index.html`/Vite, not by homepage.

#### Component props contracts (TypeScript interfaces)

All props interfaces are exported type-only from their surface file. Passive surfaces receive everything via props (slots, data, handlers) — no direct imports of other surfaces except component/view/layout per row 13.

```ts
// surface_homepage_header_component.tsx
export interface HomepageHeaderProps {
  brandName: string;
  brandIcon: string;           // Material Symbols name, e.g. "motion_photos_on"
  queueCount: number;          // badge, e.g. 2
  navLinks: HomepageNavLink[];
  user?: HomepageUserProfile;
  onOpenStudio: () => void;
  onSettings: () => void;
}

export interface HomepageNavLink {
  id: string;
  label: string;
  href: string;                // e.g. "#studio", "#queue", "#gallery"
  active?: boolean;
}

export interface HomepageUserProfile {
  name: string;                // "Devin Atelier"
  plan: string;                // "Pro License" (font-mono)
  initials: string;            // "DA"
}
```

```ts
// surface_homepage_hero_view.tsx
export interface HomepageHeroProps {
  tag: string;                 // "PSD to Video Engine"
  headline: string;            // with <span> accent segment
  headlineAccent: string;
  subhead: string;
  primaryCta: HomepageCta;     // {label, icon, href}
  secondaryCta: HomepageCta;
  metrics: HomepageMetric[];   // 3 items: value, label
  canvasLabel: string;         // "STUDIO_CANVAS // URBAN_UTILITY_HOODIE.psd"
  canvasFps: string;           // "1080p • 60fps"
  canvasStatus: 'live' | 'idle';
}

export interface HomepageCta {
  label: string;
  icon: string;                // Material Symbols name
  href: string;
  variant: 'white' | 'subtle';
}

export interface HomepageMetric {
  value: string;               // font-mono, e.g. "60 FPS"
  label: string;               // e.g. "Smooth Motion"
}
```

```ts
// surface_homepage_features_layout.tsx + feature_card_component.tsx
export interface HomepageFeaturesProps {
  eyebrow: string;             // "Core Architecture"
  heading: string;             // "Engineered for Apparel Designers"
  description: string;
  cards: HomepageFeatureCard[];
}

export interface HomepageFeatureCard {
  id: string;
  icon: string;                // Material Symbols name
  title: string;
  body: string;
  footLabel: string;           // e.g. "Direct .PSD Upload"
  footValue: string;           // e.g. "Photoshop Native"
}
```

```ts
// surface_homepage_showcase_grid_component.tsx + showcase_card_component.tsx
export interface HomepageShowcaseProps {
  eyebrow: string;             // "Curated Renders"
  heading: string;             // "Showcase Karya Desainer"
  cards: HomepageShowcaseCard[];
}

export interface HomepageShowcaseCard {
  id: string;
  imageSrc: string;
  imageAlt: string;
  duration: string;            // "00:22"
  layerBadge: string;          // "HOODIE // 12 LAYERS"
  title: string;
  description: string;
  author: string;              // font-mono
  previewHref: string;
}
```

```ts
// surface_homepage_workflow_view.tsx + workflow_step_component.tsx
export interface HomepageWorkflowProps {
  eyebrow: string;             // "Workflow"
  heading: string;             // "Three Steps From PSD to Video"
  description: string;
  steps: HomepageWorkflowStep[];
}

export interface HomepageWorkflowStep {
  number: string;              // "01" | "02" | "03"
  title: string;
  body: string;
}
```

```ts
// surface_homepage_cta_section_component.tsx
export interface HomepageCtaSectionProps {
  eyebrow: string;             // "Get Started"
  heading: string;             // "Create Your Timelapse"
  body: string;
  primaryCta: HomepageCta;
  secondaryCta: HomepageCta;
}
```

```ts
// surface_homepage_footer_component.tsx
export interface HomepageFooterProps {
  statusLabel: string;         // e.g. "Systems Operational"
  quickLinks: HomepageFooterLink[];
  copyright: string;
}

export interface HomepageFooterLink {
  label: string;
  href: string;
}
```

```ts
// surface_homepage_page_layout.tsx (layout, passive, slots injected)
export interface HomepagePageLayoutProps {
  header: React.ReactNode;
  hero: React.ReactNode;
  features: React.ReactNode;
  showcase: React.ReactNode;
  workflow: React.ReactNode;
  cta: React.ReactNode;
  footer: React.ReactNode;
}
```

```ts
// surface_homepage_router.tsx (surface:router)
export interface HomepageRoute {
  path: string;                // "/", "/studio", "/showcase"
  element: React.ComponentType<{}> | React.LazyExoticComponent<React.ComponentType<{}>>;  // lazy-loaded component reference
}

export const HOMEPAGE_ROUTES: HomepageRoute[] = [ /* ... */ ];
```

```ts
// surface_homepage_store.ts (surface:store, UI presentation state only)
export interface HomepageStoreState {
  queueCount: number;
  isMobileMenuOpen: boolean;
}

export interface HomepageStoreActions {
  setQueueCount: (n: number) => void;
  toggleMobileMenu: () => void;
}
```

Store keeps only transient UI presentation state (queue count, mobile menu open); no domain logic, no API calls (AES406 passive/smart discipline). Hook is not needed for homepage (no polling/API) — deliberately omitted to keep the surface minimal; if later added it would follow `surface_homepage_state_hook.ts` and import taxonomy only (cf. `surface_dashboard_state_hook`).

#### Layout composition & root wiring

1. `surface_homepage_page_layout.tsx` renders a `<main>` wrapper with fixed `header` (z-50, backdrop-blur, `pt-28` body offset matching reference) and the sections in document order: Hero → Features → Showcase → Workflow → CTA → Footer. It receives each rendered section as `React.ReactNode` slots (cf. `surface_shell_layout` slot pattern). `page_layout` imports NO section surface — only `--pt-*` tokens from `packages/shared/common/styles.css` (utility) and taxonomy VOs (for any VO-typed props).
2. `surface_homepage_router.tsx` exports `HOMEPAGE_ROUTES` (path → lazy element reference). The router imports nothing from homepage surfaces — only taxonomy/utility. Root resolves lazy imports.
3. `root_web_main_entry.ts`: add a homepage branch that renders `surface_homepage_page_layout` with each section surface imported and rendered as `React.ReactNode` slots passed to `page_layout`. Root imports `page_layout`, `router`, `store`, all section surfaces, and consumes `--pt-*` tokens via `@shared/common` (root row 10 may import surface). Mount behind the homepage route instead of/in addition to the dashboard `App`, gated by route.
4. `root_config_vite_entry.ts`: add alias `@homepage`: here + `homepage/src` (already exists for `@shared` → add `@homepage` alongside). No `packages/homepage/package.json` — follows existing convention where feature units are folders under the single `psd-web` package.
5. `root_tsconfig_entry.json`: add `"@homepage/*": ["homepage/src/*"]` and include `homepage/src`, `homepage/tests`.

The homepage links into existing studio anchors (`#studio`, `#showcase`) so navigation lands on dashboard routes already handled by the root entry; no new API endpoints.

#### Breakpoint strategy

| Breakpoint | Min width | Max width | Behavior |
|------------|-----------|-----------|----------|
| Compact | — | 1023px | Single-column grid, stacked nav, mobile menu toggle, hero `text-3xl`, cards full-width |
| Field Laptop | 1024px | 1439px | 2-col showcase/features, header nav visible, hero `text-5xl` |
| Studio Desktop | 1440px | — | 3-col grids, hero `text-6xl`, fixed header `h-16`, full canvas mockup |

Implemented via `--pt-breakpoint-*` CSS custom properties in `packages/shared/common/styles.css` consumed by components through inline `style` or CSS-module media queries; components reference the shared token map rather than hardcoding pixel values (single source of truth for all four pages).

#### AES orphan compliance (AES506)

- `surface_homepage_page_layout` (layout, smart-ish consumer): imported by `root_web_main_entry` (root, row 10) → not orphan.
- `surface_homepage_router` (router): imported by `root_web_main_entry` (root, row 10) → not orphan.
- `surface_homepage_store` (store): imported by `root_web_main_entry` (root, row 10) → not orphan.
- All passive components/views/layouts: imported by their parent in the composition tree → not orphan. Every surface file has at least one inbound import from its consumer (AES506 Surface Orphan).

#### Test plan (AES103 prefixes + AES704)

Test files live in `packages/homepage/tests/`, flat, prefixed. Each surface file is covered:

| Test file | Prefix | Covers | AES category |
|-----------|--------|--------|--------------|
| `unit_homepage_tokens.test.ts` | unit_ | token map exports every palette/typography/radius/spacing/breakpoint token | unit |
| `unit_homepage_header_component.test.tsx` | unit_ | header renders brand, nav, queue badge, user profile | unit |
| `unit_homepage_hero_view.test.tsx` | unit_ | hero renders tag, headline, dual CTA, 3 metrics | unit |
| `unit_homepage_feature_card_component.test.tsx` | unit_ | feature card renders icon/title/body/foot | unit |
| `unit_homepage_showcase_card_component.test.tsx` | unit_ | showcase card renders image, duration, layer badge, author | unit |
| `unit_homepage_workflow_step_component.test.tsx` | unit_ | workflow step renders number/title/body | unit |
| `unit_homepage_footer_component.test.tsx` | unit_ | footer renders status, links, copyright | unit |
| `integration_homepage_page_layout.test.tsx` | integration_ | page layout composes all sections in order, slots wired | integration |
| `integration_homepage_features.test.tsx` | integration_ | features grid composes 3 cards with breakpoint-driven columns | integration |
| `smoke_homepage_boot.test.tsx` | smoke_ | homepage boots and renders header + footer within 5s | smoke |
| `integration_homepage_navigation.test.tsx` | integration_ | CTA clicks navigate to #studio / #showcase anchors | integration |
| `acceptance_homepage_cta_flow.test.tsx` | acceptance_ | Open Studio CTA flow meets business requirement | acceptance |

### 7.5 API / Interface Changes

- New Vite alias `@homepage` → `packages/homepage/src` in `root_config_vite_entry.ts`.
- New tsconfig path `"@homepage/*": ["homepage/src/*"]` and include entries for `homepage/src`, `homepage/tests` in `root_tsconfig_entry.json`.
- `root_web_main_entry.ts` gains a homepage route branch rendering `surface_homepage_page_layout` behind `surface_homepage_router`.
- No changes to Python API, shared contracts, or existing surface packages. Existing dashboard route unchanged.

### 7.6 Data Model Changes

None. Homepage is static marketing content. The only data shapes are the TypeScript props interfaces above (presentation contracts), which live in surface files and are not persisted. No taxonomy VO additions are required; if a future requirement needs homepage-facing taxonomy (e.g. a `HomepageFeature` VO), it would go in `packages/shared/api/taxonomy_*` per AES401 and AES701.

### 7.7 Alternatives Considered

#### Alternative A: Put homepage surfaces inside `packages/shell/`

**Description:** Reuse the existing shell surface folder (`shell/surfaces/`) for homepage components instead of a new package.

**Trade-offs:**

- (+) No new package scaffolding; one less Vite alias/tsconfig entry.
- (−) Violates vertical slicing (AES702/AES705): shell is the studio dashboard, not marketing; mixing concerns pollutes `shell/surfaces/` and breaks the feature-unit model used by `input/`, `config/`, etc.
- (−) AES703 surface-folder purity: `shell/surfaces/` would hold homepage files unrelated to shell concern.

**Decision:** Rejected. New `packages/homepage/` unit preserves vertical slicing.

#### Alternative B: Single monolithic `surface_homepage_page_component.tsx`

**Description:** One surface file containing the entire landing page (all sections inline), avoiding the component/view/layout split.

**Trade-offs:**

- (+) Fewer files; simpler import graph.
- (−) AES406 sub-check 1 function-count ceiling and AES301 1000-line max risk; the reference page is large (header + hero + 3 grids + workflow + CTA + footer).
- (−) AES506 orphan granularity lost; a change to one section forces re-test of the whole page; no reuse of cards/steps.
- (−) Cannot map sections independently to test prefixes (AES103/AES704).

**Decision:** Rejected. Section-level surfaces preserve testability and AES role discipline.

#### Alternative C: Use a hook (`surface_homepage_state_hook.ts`) to hold section data

**Description:** A surface hook fetches/holds homepage content (metrics, cards, steps) and supplies it to views.

**Trade-offs:**

- (+) Centralizes data; views stay dumb.
- (−) Homepage content is static (from the reference), not API-driven; a hook adds orchestration surface with no data source.
- (−) AES201 row 13 forbids component/view/layout from importing hook; views would need data passed as props from the layout anyway, so the hook adds indirection without benefit.

**Decision:** Rejected. Data flows as props through the composition tree; no hook unless content becomes API-driven.

### 7.8 Security & Privacy Considerations

- **Threat model:** Homepage is a static, unauthenticated marketing surface (no JWT/accounts in P2, consistent with AC-008 in `integration_shell_status.test.tsx` "sends no authorization or cookie headers"). No user data is collected, stored, or transmitted by homepage surfaces.
- **Auth:** No authentication boundaries; all links (`#studio`, `#showcase`) are client-side anchors handled by existing root routing. Any future auth gating lives in the root entry/dashboard, not homepage.
- **Data handling:** No form inputs on homepage (CTAs are anchors), so no XSS via user-controlled text. All text content is static config passed as props; `dangerouslySetInnerHTML` is not used.
- **Images/video:** Showcase cards reference external image assets (same pattern as reference HTML `src=`); no video autoplay with sound; `loading="lazy"` and `decoding="async"` are recommended for img elements.
- **Privacy:** No cookies, no localStorage, no analytics script proposed in this design. If added later, it belongs in the root entry, not homepage surfaces.

### 7.9 Observability

- **Logging:** Homepage surfaces are pure presentational; no surface-level logging. Errors during section render propagate to React error boundaries at the root entry (existing pattern).
- **Metrics:** No custom metrics proposed. CTA click-through can be measured at the root/routing level if desired (out of scope for this design).
- **Alerting:** None. Homepage has no dependency on the local API, so no health/availability alerts are tied to it.
- **Accessibility (a11y):** Each surface contract includes `aria-label`/`role` cues (header nav, region landmarks for sections, button roles for CTAs, 44px touch target per `--pt-touch-target` in `shared/common/styles.css`). `prefers-reduced-motion: reduce` is honored (existing `shared/common/styles.css` rule).

### 7.10 Rollout Plan

- **Feature flag:** None required for P2 — homepage is additive static content behind a new route; it does not alter existing dashboard behavior. A future `HOMEPAGE_ENABLED` flag could be added at the root entry if gating is needed.
- **Staged rollout:**

1. PR-1..7 (see PR Plan) merge homepage package + surfaces + root wiring, behind the homepage route.
2. Dashboard route (`#studio`) unchanged; existing tests unaffected.

- **Rollback:** Revert the homepage PRs; remove `@homepage` alias and tsconfig entries; root entry falls back to dashboard-only mount. No data migration (no state persisted).

- **Merge method:** standard PR merge via GitHub (per `CONTRIBUTING.md` workflow); CI gate = `ci.yml: lint` + `ci.yml: python-tests` (web UI tests run under `npm test -- --run` per AGENTS.md Commands table).

### 7.11 References

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Product scope, source of truth | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Priority progression | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | AES 7-layer architecture, import matrix | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| AGENTS.md | Operational guide, CI gate matches ci.yml | [AGENTS.md](../../AGENTS.md) |
| CONTRIBUTING.md | Commit convention, PR workflow | [CONTRIBUTING.md](../../CONTRIBUTING.md) |
| Reference UI | Glassmorphism landing page HTML | /home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/timelapse_studio_landing_page/code.html |
| Existing surface pattern | `surface_shell_layout.tsx` slot composition | packages/shell/surfaces/surface_shell_layout.tsx |
| Existing token test | `unit_design_tokens.test.ts` | packages/tests/unit_design_tokens.test.ts |
| Existing styles | `--touch-target: 44px`, color tokens | packages/shared/common/styles.css |

### 7.12 Open Questions

None. All surface roles, suffixes, import boundaries, token schema, breakpoint map, test mapping, and root-wiring points are resolved by the AES rules and existing package conventions. The only item that could benefit from user input is whether a `HOMEPAGE_ENABLED` feature flag should gate the homepage route at mount time (currently: no flag, route always registered).

### 7.13 Key Decisions

1. **New vertical slice `packages/homepage/`** instead of extending `shell/`, to preserve AES702/AES705 vertical slicing and surface-folder purity (AES703).
2. **All files use `surface_` layer prefix** with `homepage` concern and AES-allowed surface suffixes (`component`, `view`, `layout`, `router`, `store`). Design tokens live in `packages/shared/common/styles.css` (`--pt-*` tokens, shared design system — not a surface file). Stems are ≥3 underscore-separated lowercase words (AES101/102).
3. **Import boundaries follow AES201 exactly:** utility imports nothing; router/store import only taxonomy/utility/contract(aggregate); component/view/layout import taxonomy/utility/contract(aggregate) plus other component/view/layout surfaces, but never hook/store/router/page/controller/command/entry (row 13 forbidden list).
4. **Composition is bottom-up via `React.ReactNode` slots** in `surface_homepage_page_layout`, mirroring `surface_shell_layout`; passive surfaces never import each other across forbidden roles, so there are no cycles (AES205) and no orphan surfaces (AES506).
5. **Design tokens live in `packages/shared/common/styles.css`** (`--pt-*` CSS custom properties, shared design system consumed by all four pages via `@shared/common`) rather than a per-feature TS constants file, giving a single typed source consumed by all surfaces; breakpoint map encodes Studio Desktop >=1440 / Field Laptop 1024–1439 / Compact <1024.
6. **No hook for homepage** in this design: content is static and flows as props; a hook is reserved for a future API-driven requirement.
7. **Tests are flat under `packages/homepage/tests/`** with AES103 prefixes (contract_/unit_/integration_/smoke_/e2e_/acceptance_), each surface file mapped to at least one test file.

### 7.14 PR Plan

Break the design into concrete, ordered, independently mergeable PRs. Repo is read-only for this agent; these PRs are to be opened by the user/maintainers against the default branch.

#### PR-1: Scaffold homepage package + token map

- **Title:** feat(homepage): scaffold package structure and glassmorphism token map
- **Affected files:**
  - `packages/homepage/FRD.md` (new)
  - `packages/homepage/BACKLOG.md` (new)
  - `packages/homepage/README.md` (new)
  - `packages/homepage/DESIGN.md` (new, copy of this doc)
  - `packages/shared/common/styles.css` (edit: append `--pt-*` dark design tokens + `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` glass recipes + `.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` layout helpers; shared with studio, gallery, queue)
  - `packages/homepage/tests/unit_homepage_tokens.test.ts` (new — asserts `--pt-*` tokens are exported via CSS custom properties)
  - `packages/homepage/tests/` directory (new, placeholder)
- **Dependencies:** none
- **Description:** Establish the package skeleton and docs trio per AGENTS.md/ARCHITECTURE.md conventions (no `package.json` — matches existing feature-unit convention where units are folders under the single `psd-web` package). Append the `--pt-*` dark design-system tokens, glassmorphism recipes, and shell/layout helpers to `packages/shared/common/styles.css` (shared with studio, gallery, queue). No root wiring yet so this PR is independently mergeable and does not affect the existing build.

#### PR-2: Header + footer surface components

- **Title:** feat(homepage): add header and footer surface components
- **Affected files:**
  - `packages/homepage/src/surface_homepage_header_component.tsx` (new)
  - `packages/homepage/src/surface_homepage_footer_component.tsx` (new)
  - `packages/homepage/tests/unit_homepage_header_component.test.tsx` (new)
  - `packages/homepage/tests/unit_homepage_footer_component.test.tsx` (new)
- **Dependencies:** PR-1 (tokens via `@shared/*` alias)
- **Description:** Implement passive `component` surfaces for the fixed glass header (brand, capsule nav, queue badge, user profile, CTAs) and footer (status, quick links, copyright). Props contracts as specified. Import only `--pt-*` tokens via `@shared/common` alias and `.pt-glass`/`.pt-glass-card` classes — AES201 row 13 compliant (no contract_* imports).

#### PR-3: Hero view + CTA section

- **Title:** feat(homepage): add hero view and CTA section component
- **Affected files:**
  - `packages/homepage/src/surface_homepage_hero_view.tsx` (new)
  - `packages/homepage/src/surface_homepage_cta_section_component.tsx` (new)
  - `packages/homepage/tests/unit_homepage_hero_view.test.tsx` (new)
  - `packages/homepage/tests/acceptance_homepage_cta_flow.test.tsx` (new)
- **Dependencies:** PR-1 (tokens via `@shared/common` alias)
- **Description:** Passive `view`/`component` surfaces for the hero (tag badge, headline with accent, subhead, dual CTA, metrics pill bar) and the final CTA section. Props contracts as specified; imports tokens only via `@shared/common` alias.

#### PR-4: Features layout + cards

- **Title:** feat(homepage): add features grid layout and feature card
- **Affected files:**
  - `packages/homepage/src/surface_homepage_features_layout.tsx` (new)
  - `packages/homepage/src/surface_homepage_feature_card_component.tsx` (new)
  - `packages/homepage/tests/unit_homepage_feature_card_component.test.tsx` (new)
  - `packages/homepage/tests/integration_homepage_features.test.tsx` (new)
- **Dependencies:** PR-1 (tokens via `@shared/*` alias), PR-2 (header/footer patterns for reference only — no code dependency)
- **Description:** `layout` surface composing 3 `component` feature cards (icon, title, body, foot label/value). Grid uses `--pt-space-md` / `.pt-grid` breakpoint-driven column counts from `packages/shared/common/styles.css`. Imports tokens only via `@shared/common` alias.

#### PR-5: Showcase grid + cards

- **Title:** feat(homepage): add showcase video grid and cards
- **Affected files:**
  - `packages/homepage/src/surface_homepage_showcase_grid_component.tsx` (new)
  - `packages/homepage/src/surface_homepage_showcase_card_component.tsx` (new)
  - `packages/homepage/tests/unit_homepage_showcase_card_component.test.tsx` (new)
  - `packages/homepage/tests/integration_homepage_navigation.test.tsx` (new)
- **Dependencies:** PR-1 (tokens via `@shared/*` alias)
- **Description:** `component` surface composing 3 video-card showcases (image, duration badge, layer badge, title, author, preview link). Import tokens only via `@shared/common` alias.

#### PR-6: Workflow view + steps

- **Title:** feat(homepage): add workflow view and step components
- **Affected files:**
  - `packages/homepage/src/surface_homepage_workflow_view.tsx` (new)
  - `packages/homepage/src/surface_homepage_workflow_step_component.tsx` (new)
  - `packages/homepage/tests/unit_homepage_workflow_step_component.test.tsx` (new)
- **Dependencies:** PR-1 (tokens via `@shared/*` alias)
- **Description:** `view` surface composing 3 numbered workflow steps (Upload PSD → Order Layers → Render & Export). Import tokens only via `@shared/*` alias.

#### PR-7: Page layout, router, store + root wiring

- **Title:** feat(homepage): compose page layout, router, store; wire into root entries
- **Affected files:**
  - `packages/homepage/src/surface_homepage_page_layout.tsx` (new)
  - `packages/homepage/src/surface_homepage_router.tsx` (new)
  - `packages/homepage/src/surface_homepage_store.ts` (new)
  - `packages/homepage/tests/integration_homepage_page_layout.test.tsx` (new)
  - `packages/homepage/tests/smoke_homepage_boot.test.tsx` (new)
  - `packages/root_config_vite_entry.ts` (edit: add `@homepage` alias)
  - `packages/root_tsconfig_entry.json` (edit: add `@homepage/*` path + include entries)
  - `packages/root_web_main_entry.ts` (edit: add homepage route branch)
- **Dependencies:** PR-1..PR-6 (all surface files)
- **Description:** Compose all sections into `surface_homepage_page_layout` via `React.ReactNode` slots. Define `HOMEPAGE_ROUTES` in the router (imports only taxonomy/utility — no surface imports, AES201 row 12 compliant). Store holds transient UI state (queue count, mobile menu). Register `@homepage` alias in Vite and tsconfig; mount homepage behind the router in `root_web_main_entry.ts` without altering the dashboard route. This is the final integration PR; CI gate runs `ci.yml: lint` + `ci.yml: python-tests`.

#### PR-8: Harden test suite

- **Title:** test(homepage): complete test coverage
- **Affected files:**
  - `packages/homepage/tests/smoke_homepage_boot.test.tsx` (refine, if not done in PR-7)
- **Dependencies:** PR-7 (all surfaces present)
- **Description:** `smoke_` test asserting homepage boots and renders header + footer within 5s. The token test (`unit_homepage_tokens.test.ts`) was already added in PR-1, completing AES704 test-suite coverage (each required prefix present at least once).
