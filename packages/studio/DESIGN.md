# DESIGN — Studio Surface (`packages/studio`)

> **Document:** `packages/studio/DESIGN.md` (copied from the merged 4-surface design document, section 4 "Studio Surface")
> **Author:** @raka (placeholder)
> **Date:** 2026-11-08
> **Status:** Draft
> **Condition:** [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) + [ARCHITECTURE.md](../../ARCHITECTURE.md) + [AGENTS.md](../../../AGENTS.md)
> **Scope:** Studio landing surface member — passive `surface(component)` landing component consuming the shared `--pt-*` dark glassmorphism design system in `packages/shared/common/styles.css`.

---

## 4. Studio Surface — `packages/studio/src/surface_studio_landing_component.tsx`

### 4.1 Overview

PSD Timelapse has no dedicated studio landing surface today. The existing web UI surfaces under `packages/{shell,config,errors,input,output,progress,run}/` are utilitarian feature panels (status bar, input inspector, run controls) rendered by the shell composition root. There is no marketing-grade entry surface that sells the Timelapse Studio to motion designers and creative technologists.

This design specifies a new passive React surface component — `surface_studio_landing_component.tsx` — under the new `packages/studio/` member, reproducing the dark glassmorphism landing page from the reference visual `/home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/timelapse_studio_landing_page/code.html` (hero, studio canvas mockup, layer-decomposition inspector, timeline scrub control, feature cards, showcase reel, workflow steps, CTA, footer). The reference establishes the visual design language (colors, glass cards, backdrop blur, specular glows, typography, 44px touch targets); implementation styling uses plain CSS custom properties bound to `.pt-*` classes in `packages/shared/common/styles.css` — no Tailwind, no PostCSS, no new CSS tooling.

It is **design for code only**: no implementation, no production source, no commits. The document defines tokens, layout, components, states, breakpoints, accessibility, risks, and AES conformance so an implementation PR can be written against it.

### 4.2 Background & Motivation

**Current state.** The packages workspace holds feature members (`input`, `output`, `run`, `progress`, `config`, `errors`, `shell`, `client`, `auth`, `tenant`, `jobs`, `upload`, `dashboard`) plus `packages/shared/`. Each feature member carries `src/surface_*_component.tsx` passive surfaces, `FRD.md`, `BACKLOG.md`, and tests. `packages/shell/surfaces/` holds `surface_shell_layout.tsx`, `surface_shell_status_component.tsx`, `surface_dashboard_state_hook.ts`. The composition root is `packages/root_web_main_entry.ts` (mounts `DashboardRoot` → `App`); `packages/root_web_container.ts` is the DI container only. There is no `studio` member and no landing page.

**Pain points.**

1. No visual identity surface exists for the studio product; the shell is a developer dashboard, not a designer-facing landing page.
2. The reference `code.html` establishes a glassmorphism design language (surfaces #05080c…#2e3b50, primary #a2c9ff/#2f81f7/#58a6ff, Inter + JetBrains Mono, backdrop blur, specular glows, 44px touch targets) that is not captured in `packages/shared/common/styles.css` (which holds a light theme).
3. AES rules (AES703, AES705, AES201 #13, AES406) must be followed for any new surface, but no design spec exists to govern where a studio surface lives or what it may import.

**Proposed solution.** Add a `studio` surface member with a single passive `surface(component)` landing component at `packages/studio/src/surface_studio_landing_component.tsx`, styled from a new dark glassmorphism token layer in `packages/shared/common/styles.css`, consuming no Contract/Agent/Capabilities (passive surface per AES406, AES201 #13 allows taxonomy + contract(aggregate) + utility but passive narrows to taxonomy-only).

### 4.3 Goals & Non-Goals

#### Goals

- Specify a passive React surface component `StudioLanding` under `packages/studio/src/` matching the `code.html` reference visual.
- Define the dark glassmorphism design-token palette (colors, typography, radius, spacing, touch targets) to extend `packages/shared/common/styles.css`.
- Specify layout, breakpoints, component anatomy, states, accessibility (ARIA, keyboard, reduced motion), and implementation risks.
- Demonstrate strict AES conformance: naming (AES101/AES102), import matrix (AES201 #13), surface role (AES406), folder purity (AES703), member-root placement (AES705), line limits (AES301/AES302).
- Produce a concrete, ordered, independently mergeable PR plan (PR-4 explicitly sequenced/blocked on the router decision).

#### Non-Goals (explicitly out of scope for this design)

- No implementation code in the repo (this repo is read-only for this task).
- No active domain logic, no Contract aggregate consumption, no API calls (passive surface only).
- No state management (no store/hook/action/screen/router roles in this surface).
- No routing integration, no feature-flag wiring, no backend changes.
- No Python/modules changes; the Python API (GET /api/health, POST /api/renders, etc.) is untouched.
- No new CSS tooling dependencies (Tailwind/PostCSS/autoprefixer); styling is plain CSS custom properties + classes.

### 4.4 Proposed Design

#### AES conformance summary

| Rule | Requirement | How this design satisfies it |
|------|-------------|------------------------------|
| AES101 | File stem `layer_concept[_…]_suffix`, all-lowercase, ≥3 underscore-separated words | `surface_studio_landing_component` |
| AES102 | Surface allowed suffixes: `command\|controller\|page\|view\|component\|router\|layout\|hook\|store\|action\|screen` | Suffix `component` |
| AES201 #13 | `surface(component\|view\|layout)` allowed imports: taxonomy, contract(aggregate), utility | Passive surface imports nothing from architectural layers (AES406 narrows the allowance) |
| AES406 | Passive surface: no business logic, no direct domain calls, no Contract/Agent/Capabilities imports | Purely presentational; props are data only |
| AES703 | Surface folder holds only `surface_*` files; requires DESIGN.md + BACKLOG.md | `packages/studio/src/` holds only surface_* files; DESIGN.md + BACKLOG.md added at `packages/studio/` |
| AES705 | Member dir root must not hold surface_* files | File lives in `packages/studio/src/`, not `packages/studio/` root |
| AES301/AES302 | File between 5 and 1000 lines | Root component under 1000 lines; sub-components split into sibling files (see PR Plan PR-2) |

#### Design-system research (context7 / React best practices)

Resolved `/reactjs/react.dev` and queried design-system best practices (per task constraint). Applied React 19.1.0 patterns:

- Function components with props interfaces; no class components.
- Composition over configuration: landing page composed of presentational sub-components receiving `className`/`children` overrides.
- Accessibility via ARIA roles, `aria-label`, `aria-current`, `aria-valuenow`, `aria-valuetext`, `aria-hidden`, focus management, and `prefers-reduced-motion`.
- TypeScript 5.8 strict; branded VOs reused from `packages/shared/api/taxonomy_shared_api_vo.ts` only where a boundary type is needed (none required for a purely passive landing surface).

#### Mermaid — component hierarchy

```mermaid
graph TD
    App[App root / route :: root_web_main_entry.ts] --> StudioLanding[surface_studio_landing_component.tsx :: StudioLanding]
    StudioLanding --> Header[surface_studio_header_component.tsx :: StudioHeader]
    StudioLanding --> Hero[surface_studio_hero_component.tsx :: StudioHero]
    StudioLanding --> CanvasMockup[surface_studio_canvas_component.tsx :: StudioCanvasMockup]
    CanvasMockup --> LayerInspector[surface_studio_layer_inspector_component.tsx :: LayerDecompositionInspector]
    CanvasMockup --> TimelineScrub[surface_studio_timeline_component.tsx :: TimelineScrubControl]
    StudioLanding --> FeatureGrid[surface_studio_features_component.tsx :: FeatureGrid]
    StudioLanding --> ShowcaseReel[surface_studio_showcase_component.tsx :: ShowcaseReel]
    StudioLanding --> WorkflowSteps[surface_studio_workflow_component.tsx :: WorkflowSteps]
    StudioLanding --> CTA[surface_studio_cta_component.tsx :: CTABanner]
    StudioLanding --> Footer[surface_studio_footer_component.tsx :: StudioFooter]
    TokenLayer[(packages/shared/common/styles.css :: glassmorphism tokens)] -.-> StudioLanding
```

#### Mermaid — data / render flow (passive, one-way)

```mermaid
sequenceDiagram
    participant Route as Route / composition root (root_web_main_entry.ts)
    participant SL as StudioLanding (passive surface)
    participant Tokens as CSS tokens (shared/common/styles.css)
    Route->>SL: render(props: StudioLandingProps)
    SL->>Tokens: resolve var(--pt-*)
    SL->>SL: sub-components receive className/children
    SL-->>Route: static JSX, no side effects, no API calls
```

#### Design tokens

All studio surfaces consume the shared dark design system in `packages/shared/common/styles.css` (`--pt-*` tokens, `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` glassmorphism classes, `.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` layout helpers). This is the single source of truth for all four web pages (homepage, studio, gallery, queue). No per-feature `--studio-*` token block is maintained — studio references the shared `--pt-*` tokens instead, so the studio page renders with the same colors, type scale, radius, spacing, breakpoints, and 44px touch target as homepage, gallery, and queue.

Token map consumed by studio surfaces (all defined in `packages/shared/common/styles.css`):

| Token group | `--pt-*` tokens | Value |
|-------------|-----------------|-------|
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
| Breakpoints | `--pt-breakpoint-compact` / `--pt-breakpoint-field-laptop` / `--pt-breakpoint-studio-desktop` | 0 / 1024px / 1440px |
| Motion | `--pt-duration-fast` / `--pt-duration-base` / `--pt-ease` | 0.2s / 0.3s / cubic-bezier(0.16, 1, 0.3, 1) |

Glassmorphism classes (used identically across all four pages):

- `.pt-glass` — backdrop-blur glass (blur 20px, border rgba(255,255,255,0.08))
- `.pt-glass-card` — glass card (linear-gradient surface, blur 16px)
- `.pt-glass-elevated` — elevated glass (stronger shadow)

Layout helpers (used by the studio shell):

- `.pt-shell` — dark shell (`--pt-surface-lowest`, `--pt-on-surface`, `--pt-font-sans`)
- `.pt-header` — fixed 4rem header (z-50, backdrop-blur)
- `.pt-main` — main content with `padding-top: 4rem` header offset
- `.pt-grid` — responsive grid (1 col / 2 col @1024px / 3 col @1440px)

Fonts: Inter (sans) + JetBrains Mono (mono), matching reference `<link>` imports; loaded via the root `index.html`/Vite.

#### Breakpoints

Studio uses the shared breakpoint map from `packages/shared/common/styles.css` (`--pt-breakpoint-*` tokens), aligned with homepage, gallery, and queue:

| Breakpoint | Min width | Max width | Behavior |
|------------|-----------|-----------|----------|
| Compact | — | 1023px | Single column, stacked nav, mobile menu toggle, hero text-3xl, cards full-width |
| Field Laptop | 1024px | 1439px | 2-col showcase/features, header nav visible, hero text-5xl |
| Studio Desktop | 1440px | — | 3-col grids, hero text-6xl, fixed header h-16, full canvas mockup |

Implemented via `.pt-grid` responsive helper and `--pt-breakpoint-*` CSS custom properties; no Tailwind class names are used in the design.

#### Component specification (design only)

All sub-components are passive presentational components. Each accepts a `className` override and `children` where compositional. No component imports Contract, Capabilities, Agent, or Utility. Props are plain data or event callbacks that the composition root binds (callbacks are typed `() => void`, carrying no domain logic).

##### `StudioLanding` (root surface component)

File: `packages/studio/src/surface_studio_landing_component.tsx`
Suffix: `component` (role: surface(component|view|layout))

```tsx
// design-only interface; no implementation in this document
import type { JSX } from "react";

export interface StudioLandingProps {
  className?: string;
  /** Optional analytics/route label emitted by the composition root. */
  dataQa?: string;
}

export function StudioLanding({ className, dataQa }: StudioLandingProps): JSX.Element
```

Structure:

- `<header>` fixed top: brand (`Timelapse Studio` wordmark + inline SVG `motion_photos_on` icon), capsule nav (Home/Studio/Queue/Gallery), settings button, primary CTA (`Buka Studio`), user chip (`Devin Atelier`, `Pro License`).
- `<main>`: Hero → Studio Canvas Mockup → Feature Grid → Showcase Reel → Workflow Steps → CTA Banner.
- `<footer>`: copyright, quick links, status indicator.

Root line budget: AES301 caps source files at 1000 lines. The root component is kept under ~300 lines; sub-components live in sibling files (see PR Plan PR-2) so no single file approaches the cap.

##### `StudioHero`

Headline (`Turn Layered PSD Into Cinematic Timelapse`), subhead, dual CTA (primary `Open Studio`, subtle `Examples`), metrics pill bar (60 FPS / 1080p / < 15s cloud render).

##### `StudioCanvasMockup`

Glass mockup window (`STUDIO_CANVAS // URBAN_UTILITY_HOODIE.psd`), live-render pill (`1080p • 60fps`), centered hero image, floating layer-decomposition inspector (left stack L08/L04/L01 with opacity/blend), floating sequence timeline (right), bottom timeline scrub bar (play/pause, timecode `00:14.28 / 00:22.00`, speed `1.0X`, quality `HIGH`, progress track).

##### `LayerDecompositionInspector` + `TimelineScrubControl`

Extracted sub-components of the canvas mockup (see hierarchy above) for testability. Scrub control exposes `aria-valuenow`, `aria-valuetext`, `aria-valuemin`, `aria-valuemax`, keyboard (ArrowLeft/Right/Space).

##### `FeatureGrid`

3 cards (Instant PSD Parsing, Layer Sequencing, Cinematic Export) with inline SVG icons, glass cards, specular edge.

##### `ShowcaseReel`

Grid of video cards (1–3 columns by breakpoint), each with grayscale poster, play overlay, duration badge, layer-count chip, title, description, author, `Lihat Preview` link.

##### `WorkflowSteps`

3 numbered steps (Upload PSD → Order Layers → Render & Export) with connecting rule lines.

##### `CTABanner` + `StudioFooter`

Centered CTA (Open Studio / Explore); footer with copyright, font-mono quick links, live status dot.

#### States

| State | Trigger | Visual treatment |
|-------|---------|------------------|
| idle | initial | glass cards at rest opacity |
| hover | pointer over card/button | `border` highlight, slight lift, subtle bg |
| active/pressed | mousedown | scale-down press |
| focus-visible | keyboard | focus-visible ring, `outline-offset` |
| reduced motion | `prefers-reduced-motion` | `animation: none; transition: none` |
| disabled | composition root binds | `opacity: 0.45`, `cursor: not-allowed`, `pointer-events: none` |

No loading/error/empty states: the surface is static marketing content; any async behavior (video playback, API) is owned by the composition root, not this surface.

#### Accessibility

- Semantic HTML: `<header>`, `<nav>`, `<main>`, `<section>`, `<footer>`.
- `aria-label` on landmark sections (`aria-label="Studio navigation"`, `aria-label="Showcase reel"`, etc.).
- `aria-current="page"` on active nav link.
- Buttons use `<button type="button">`; icon-only buttons have `aria-label`.
- Images carry `alt`; decorative images use `aria_hidden="true"`.
- Color contrast: text on dark background meets WCAG AA (white/#f1f5f9 body; primary #a2c9ff used with dark text on white buttons only).
- 44px minimum touch target (`--pt-touch-target`) on all interactive controls.
- `prefers-reduced-motion` disables all animations/transitions.
- Focus-visible ring for keyboard navigation.

#### File layout (spec)

```text
packages/studio/
├── FRD.md            (created with PR-1 scaffolding; see PR Plan)
├── BACKLOG.md        (required pair; specified here)
├── DESIGN.md         (required pair; specified here — this design doc is the source)
├── src/
│   ├── surface_studio_landing_component.tsx   (root surface component; < 1000 lines)
│   ├── surface_studio_header_component.tsx
│   ├── surface_studio_hero_component.tsx
│   ├── surface_studio_canvas_component.tsx
│   ├── surface_studio_layer_inspector_component.tsx
│   ├── surface_studio_timeline_component.tsx
│   ├── surface_studio_features_component.tsx
│   ├── surface_studio_showcase_component.tsx
│   ├── surface_studio_workflow_component.tsx
│   ├── surface_studio_cta_component.tsx
│   └── surface_studio_footer_component.tsx
└── tests/
    └── integration_studio_landing.test.tsx    (spec: smoke render + a11y)
```

`packages/studio/src/` holds only `surface_*` files (AES703 surface-folder purity). `tests/` is a sibling of `src/` at member level, matching every existing member (`packages/{config,errors,input,output,progress,run}/tests/`); it is not nested under `src/` and contains no `surface_*` files, so AES703 is not violated.

#### API / Interface Changes

No existing API changes. New surface interface (design-only TypeScript):

```tsx
// packages/studio/src/surface_studio_landing_component.tsx  (spec — not implemented)
import type { JSX } from "react";

/**
 * Passive surface (role: component). Imports nothing from Contract/
 * Capabilities/Agent/Utility per AES406; AES201 #13's allowance
 * (taxonomy + contract(aggregate) + utility) is narrowed to effectively
 * none because this landing surface needs no boundary types.
 *
 * AES705: file placed under packages/studio/src/, not member root.
 */
export interface StudioLandingProps {
  className?: string;
  dataQa?: string;
}

export function StudioLanding(props: StudioLandingProps): JSX.Element;
```

Before/after:

- Before: no `packages/studio/` member; no landing surface exists.
- After: `packages/studio/src/surface_studio_landing_component.tsx` (plus sibling sub-component files) exists as passive surfaces; `packages/studio/DESIGN.md` and `packages/studio/BACKLOG.md` added (AES703).

#### Data Model Changes

None. The surface is passive and presentational. It does not consume `DashboardSnapshot`, `RunHandle`, `ProgressSnapshot`, or any Contract aggregate. No taxonomy VOs are required, though branded types from `packages/shared/api/taxonomy_shared_api_vo.ts` (`InputPath`, `RunId`, `OutputPath`) are reserved for a future smart variant that binds to the composition root.

No migrations. No storage changes.

#### Alternatives Considered

##### Alternative A — Smart surface consuming `IDashboardAggregate` (Contract)

Make `StudioLanding` a smart surface that imports `IDashboardAggregate` from `packages/shared/api/contract_dashboard_aggregate.ts` and renders live health/run state.

| Aspect | Assessment |
|--------|------------|
| AES conformance | Violates AES406 passive rule for a marketing landing surface; AES201 #13 permits contract(aggregate) for surface(component) but AES406 reserves smart-surface Contract consumption for surfaces that drive domain actions. |
| Fit | Poor — the landing page is static marketing content with no domain actions. |
| Complexity | High — requires orchestrator wiring, polling, error handling. |

**Decision:** Rejected. Passive surface, no architectural-layer imports.

##### Alternative B — Place surface file at member root `packages/studio/surface_studio_landing_component.tsx`

Follows no existing pattern; every other feature member puts surfaces under `src/` (`packages/{config,errors,input,output,progress,run}/src/surface_*_component.tsx`) or `shell/surfaces/`.

| Aspect | Assessment |
|--------|------------|
| AES conformance | Violates AES705 Member-Root Placement (member dir root must not hold surface_* files). |
| Fit | Poor — inconsistent with workspace convention. |

**Decision:** Rejected. File goes under `packages/studio/src/`.

##### Alternative C — Plain CSS tokens (chosen) vs. a new CSS tooling stack

The reference `code.html` uses Tailwind arbitrary values (`bg-[#080b10]`, `backdrop-blur-2xl`), but `packages/package.json` has no `tailwindcss`, `postcss`, or `autoprefixer`, and `packages/shared/common/styles.css` is plain CSS. Adding Tailwind would require new dependencies and a PostCSS/Vite pipeline that does not exist.

| Aspect | Plain CSS tokens (chosen) | New CSS tooling (Tailwind) |
|--------|---------------------------|----------------------------|
| Dependencies | None — extends existing `styles.css` | Requires tailwindcss + postcss + autoprefixer + Vite plugin |
| AES/arch fit | Extends existing token pattern | Introduces a new build step not present in workspace |
| Consistency | Matches `packages/shared/common/styles.css` conventions | One-off stack, diverges from workspace |

**Decision:** Plain CSS custom properties (`--pt-*`) + `.pt-*` classes in `packages/shared/common/styles.css`; no Tailwind, no PostCSS, no new dependency.

##### Alternative D — Single monolithic component vs. split sub-components

Monolith keeps AES302 (min 5 lines) trivially but risks AES301 (>1000 lines) and AES506 (surface must be imported by consumer; sub-components are internal).

**Decision:** Split into named sub-components in sibling `surface_studio_*_component.tsx` files within PR-2; root stays under ~300 lines, well under the AES301 1000-line cap.

#### Security & Privacy Considerations

| Threat | Severity | Mitigation |
|--------|----------|------------|
| No user data collected | — | Surface is static; no form submission, no cookies, no localStorage. |
| XSS via image `alt` / user-generated text | Low | All text is hardcoded design copy; any future dynamic text must be JSX-escaped (React default). |
| External image hotlinking (reference uses `lh3.googleusercontent.com`) | Medium | Design specifies placeholder assets; implementation must self-host or use allow-listed CDN with `referrerPolicy` and `loading="lazy"`. |
| Reduced motion / vestibular | Low | `prefers-reduced-motion` disables animations; no autoplaying video with audio. |
| Focus traps / keyboard navigation | Low | Semantic buttons/links; no custom widgets requiring ARIA beyond standard landmarks. |
| Auth / session | — | No authentication boundary; landing surface is public. No secrets in component. |

#### Risks (non-security)

| Risk | Severity | Mitigation |
|------|----------|------------|
| `backdrop-filter` browser support (glassmorphism) | Medium | `backdrop-filter` is unsupported in some older browsers; falls back to translucent background + border only (no blur). Provide a solid-color fallback via `@supports not (backdrop-filter: ...)`. |
| Animation performance on low-end devices | Medium | Glass blur + specular glows can cause paint cost; scope animations to `opacity`/`transform` only, gate behind `prefers-reduced-motion`, and test on representative hardware. |
| External asset hotlinking | Medium | Reference hotlinks `lh3.googleusercontent.com` images; implementation must self-host or use allow-listed CDN to avoid broken/third-party assets. |
| Dependency gaps (router, icons) | Medium | No router (react-router-dom) and no icon library exist in `packages/package.json`; inline SVG used for icons, route registration deferred (see Open Questions / PR-4). |

#### Observability

- **Logging:** None (passive surface, no side effects). The composition root may log route mounts; out of scope.
- **Metrics:** None. Optional `dataQa` prop enables test/selectors; no analytics events in this design.
- **Alerting:** None.
- **Tracing:** None.
- If the surface is later converted to smart, add a `studio.landing.render` counter and route-mount span; not specified here.

#### Rollout Plan

- **Feature flag:** Not required for a static landing surface. If gated, a route-level flag `studio.landing.enabled` (default off) checked by the composition root.
- **Staged rollout:** PR 1 adds tokens + member scaffolding; PR 2 adds the surface component + sibling sub-components; PR 3 adds tests; PR-4 wires the route (sequenced after PR-2, blocked on router decision). Each PR is independently mergeable subject to its stated dependencies.
- **Rollback:** Remove the route import and delete `packages/studio/`; no data migration, no state to roll back.
- **Canary:** N/A (client-side static surface; no server deploy).

#### Open Questions

1. **Router dependency for `/studio` route.** `packages/package.json` has no router (no `react-router-dom`). PR-4 targets `packages/root_web_main_entry.ts` (the composition root that mounts `DashboardRoot` → `App`) at route path `/studio`, but introducing a router is an unresolved dependency decision. Confirm whether to add `react-router-dom` or mount `StudioLanding` via a conditional in `DashboardRoot` without a router.
2. **Feature-flag gating.** Decide whether `/studio` is gated behind `studio.landing.enabled` (default off) checked by `root_web_main_entry.ts`, or shipped ungated.
3. **Asset self-hosting.** Confirm whether showcase/poster images are self-hosted or served from an allow-listed CDN; the reference hotlinks `lh3.googleusercontent.com`.
4. **Icon confirmation.** Inline SVG is specified (Issue 3 resolution); confirm no icon library (`lucide-react`, `react-icons`, `@mui/icons-material`) should be added to `packages/package.json`.

#### Key Decisions

1. **Passive `surface(component)` at `packages/studio/src/surface_studio_landing_component.tsx`** — AES102 suffix `component`; AES705 satisfied (not member root); AES406 satisfied (no domain logic, no Contract/Agent/Capabilities imports).
2. **Imports: none from architectural layers** — AES201 #13 allows taxonomy + contract(aggregate) + utility, but AES406 narrows passive surfaces to no Contract/Utility. The landing surface needs no boundary types, so it imports nothing from the architectural layers.
3. **Plain CSS token layer in `packages/shared/common/styles.css`** — `--pt-*` variables + `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` recipes sourced from `code.html`; no Tailwind, no PostCSS, no new dependency (resolves Issue 1).
4. **Inline SVG icons only** — no icon library added to `packages/package.json`; passive surfaces reference inline SVG icons (resolves Issue 3).
5. **Split sub-components into sibling files within PR-2** — root stays under ~300 lines; AES301 1000-line cap respected (resolves Issue 2).
6. **PR-4 targets `packages/root_web_main_entry.ts`** at route path `/studio`; marked sequenced/blocked on the router dependency decision (resolves Issue 4).
7. **No implementation in this design** — TypeScript signatures and CSS are specification artifacts only; production code is left to implementation PRs.

#### PR Plan

Each PR is independently mergeable and ordered. No PR modifies `packages/` source until the previous PR is merged.

| # | Title | Affected files | Dependencies | Description |
|---|-------|----------------|--------------|-------------|
| 1 | Add studio design tokens and member scaffolding | `packages/shared/common/styles.css` (append `--pt-*` dark design tokens + `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` recipes + `.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` helpers, shared with homepage/gallery/queue); `packages/studio/FRD.md` (new); `packages/studio/DESIGN.md` (new); `packages/studio/BACKLOG.md` (new) | None | Establish the dark glassmorphism token layer sourced from `code.html`, and create the `studio` member with the AES703-required DESIGN.md + BACKLOG.md doc pair plus AES706-required FRD.md (module folders under `packages/` require an FRD.md). No surface source yet. |
| 2 | Create passive `StudioLanding` surface component + sibling sub-components | `packages/studio/src/surface_studio_landing_component.tsx` (root, < 1000 lines per AES301) PLUS sibling files: `surface_studio_header_component.tsx`, `surface_studio_hero_component.tsx`, `surface_studio_canvas_component.tsx`, `surface_studio_layer_inspector_component.tsx`, `surface_studio_timeline_component.tsx`, `surface_studio_features_component.tsx`, `surface_studio_showcase_component.tsx`, `surface_studio_workflow_component.tsx`, `surface_studio_cta_component.tsx`, `surface_studio_footer_component.tsx` | PR-1 | Root surface component (suffix `component`, role surface(component), no Contract/Capabilities/Agent/Utility imports) plus ten sibling sub-component files. Root kept under ~300 lines; AES301 1000-line cap respected. Inline SVG icons only; plain CSS classes bound to `--pt-*` tokens. |
| 3 | Add Vitest smoke + accessibility tests | `packages/studio/tests/integration_studio_landing.test.tsx` (new) | PR-2 | Render `StudioLanding` with jsdom; assert landmarks/ARIA, 44px touch-target classes, `prefers-reduced-motion` behavior. Follows existing `packages/{config,errors,...}/tests/integration_*.test.tsx` pattern. |
| 4 | Wire studio landing route in composition root | `packages/root_web_main_entry.ts` (add `StudioLanding` to registry, mount at route path `/studio` behind optional flag `studio.landing.enabled`) | PR-2 | Mount `StudioLanding` at `/studio` in `packages/root_web_main_entry.ts`, which currently mounts `DashboardRoot` → `App`. **Blocked on Open Question #1** (router dependency: `react-router-dom` is not in `packages/package.json`). Sequenced after PR-2; mergeable once the router decision is resolved. |

**End of PR Plan.**
