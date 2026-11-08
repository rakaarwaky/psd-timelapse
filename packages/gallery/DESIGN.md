# DESIGN — Gallery Surface

> **Document:** `packages/gallery/src/surface_gallery_component.tsx` + `packages/gallery/DESIGN.md` + `packages/gallery/BACKLOG.md`
> **Author:** @raka (placeholder)
> **Date:** 2026-11-08
> **Status:** Draft
> **Condition:** [PRD.md](../../PRD.md) + [ARCHITECTURE.md](../../ARCHITECTURE.md) + [AGENTS.md](../../../AGENTS.md)
> **Scope:** Gallery feature unit — passive surface component at `packages/gallery/src/surface_gallery_component.tsx`, consuming Taxonomy VOs only.

## Table of Contents

1. [Overview](#1-overview)
2. [Background & Motivation](#2-background--motivation)
3. [Goals & Non-Goals](#3-goals--non-goals)
4. [Proposed Design](#4-proposed-design)
5. [Component Props Interface](#5-component-props-interface)
6. [Component Anatomy](#6-component-anatomy)
7. [Token Usage](#7-token-usage)
8. [CSS Class Mapping](#8-css-class-mapping)
9. [Responsive Behavior / Breakpoints](#9-responsive-behavior--breakpoints)
10. [States](#10-states)
11. [Data Flow](#11-data-flow)
12. [API / Interface Changes](#12-api--interface-changes)
13. [Data Model Changes](#13-data-model-changes)
14. [Alternatives Considered](#14-alternatives-considered)
15. [Security & Privacy Considerations](#15-security--privacy-considerations)
16. [Observability](#16-observability)
17. [Rollout Plan](#17-rollout-plan)
18. [References](#18-references)
19. [Open Questions](#19-open-questions)
20. [Key Decisions](#20-key-decisions)
21. [PR Plan](#21-pr-plan)

---

## 1. Overview

The PSD Timelapse Web UI currently surfaces rendered outputs through the `output/` feature unit (single-run download panel) and the `dashboard/` feature unit (terminal-run evidence). There is no dedicated surface for browsing a grid of completed timelapse renders. This design introduces a new `gallery/` feature unit whose surface file lives at `packages/gallery/src/surface_gallery_component.tsx`. The gallery renders a grid of completed timelapse renders: one featured render card plus a recent-renders grid, modeled after the Obsidian Glass GLASSMORPISM design system.

The surface is a passive surface (role suffix `component`) under AES102/AES406. It consumes only Taxonomy view-model VOs (`DashboardSnapshot` via `taxonomy_shared_api_vo.ts`). It performs no business logic, no orchestration, and no direct domain calls. Typography uses Inter (primary UI) plus JetBrains Mono (technical/metric labels, timecodes, file sizes, dimensions).

## 2. Background & Motivation

**Current state:** Completed renders are visible only as terminal evidence inside the dashboard `RunResult` / `OutputMeta` pair, rendered by `packages/output/src/surface_output_download_component.tsx` as a single-run download panel. Operators have no browseable gallery of historical renders, no featured-render spotlight, and no recent-renders grid.

**Pain points:** Users must re-run or re-inspect a PSD to re-surface a prior render; there is no at-a-glance grid of finished artifacts with duration, resolution, fps, file size, and layer count.

**Why this change:** PRD goals call for a Web UI surface family (P1 feature units) that showcases completed renders. A dedicated gallery surface completes the output story: input → run → output → gallery. It reuses the existing `DashboardSnapshot` Taxonomy view-model VO and `OutputMeta`/`RunResult` taxonomy VOs so no new contract or capability is required at the surface layer.

## 3. Goals & Non-Goals

### Goals

- Surface file at `packages/gallery/src/surface_gallery_component.tsx`, role suffix `component` (passive surface).
- Render a featured render card (large, left/top) plus a recent-renders grid (multiple cards).
- Model the card data on `OutputMeta` / `RunResult`: video path, file size, fps, dimensions, layer count, duration.
- Apply GLASSMORPISM tokens (colors, typography, rounded, spacing) with Inter + JetBrains Mono.
- States: empty, loading, error, loaded.
- AES compliance: imports limited to Taxonomy + Utility (shared styles); no business logic; no bypass comments (`ts-ignore`, `todo`, `fixme`, etc.).

### Non-Goals

- No new Taxonomy VOs, Contract protocols, or Capabilities at this design stage (surface consumes existing `DashboardSnapshot`).
- No data fetching, polling, or orchestration inside the surface (data arrives via props).
- No PSD parsing, render scheduling, or file I/O in the surface.
- No hosted/multi-tenant behavior (P3).
- No tests (PR-3) and no route wiring (PR-2) in this PR.

## 4. Proposed Design

### Surface role and AES compliance

Per AES102 Layer Suffix Policy, the `surface` layer allows suffix `component`. Per AES201 Import Matrix row 13 (`surface(component|view|layout)`), allowed imports are `taxonomy`, `contract(aggregate)`, `utility`; forbidden are `agent`, `contract`, `capabilities`, `surface(command|controller|page|entry|hook|store|action|screen|router)`, `root`.

Per AES201 row 13 clarification, row 13 lists `contract(aggregate)` in its Allowed cell but `contract` broadly in its Forbidden cell. `contract(aggregate)` in the allowed cell is treated as superseded by the `contract` forbidden cell, so passive component surfaces import only Taxonomy VOs — they never import Contract types directly.

Per AES406 sub-check 2, the passive surface carries no active domain logic. Per AES406 sub-check 3, no direct domain calls (`lint_path(`, `walk_rs_files(`) or equivalents.

The surface imports:

- `../../shared/api/taxonomy_shared_api_vo` — Taxonomy VOs: `DashboardSnapshot`, `OutputMeta`, `RunResult`, `RunHandle`.
- `../../shared/api/taxonomy_shared_state_constant` — `TERMINAL_STATES`, `IDLE_STATE` (constants, allowed via taxonomy).
- `../../shared/common/styles.css` — shared token CSS custom properties (utility).

The surface does NOT import `contract_dashboard_aggregate.ts` directly.

### Mermaid architecture diagram

```mermaid
flowchart TD
    subgraph TAX["Taxonomy layer (shared/api)"]
        TSVO[taxonomy_shared_api_vo.ts]
        TSC[taxonomy_shared_state_constant.ts]
    end
    subgraph UTIL["Utility layer (shared/common)"]
        STY[styles.css tokens]
    end
    subgraph SURF["Surface layer (gallery/src)"]
        GC[surface_gallery_component.tsx]
    end
    subgraph CONSUMER["Composition root / shell"]
        ROOT[root_web_container.ts / App]
    end

    TSVO --> GC
    TSC --> GC
    STY --> GC
    GC --> ROOT
    ROOT -.->|provides DashboardSnapshot props| GC

    note right of GC: Passive surface (role: component).<br/>Consumes DashboardSnapshot + OutputMeta/RunResult.<br/>No business logic, no domain calls.
```

## 5. Component Props Interface

```tsx
import type {
  DashboardSnapshot,
  OutputMeta,
  RunResult,
} from "../../shared/api/taxonomy_shared_api_vo";

export interface GallerySurfaceProps {
  /** Canonical dashboard view-model from Taxonomy. Sole data source. */
  snapshot: DashboardSnapshot;
  /** Featured run override. Optional; the composition root decides which run is featured. */
  featuredRun?: RunResult | null;
  /** Recent renders list. Consumer pre-caps; surface renders what it receives. */
  recentRuns?: RunResult[] | null;
  /** Output meta per run, keyed by run_id. Consumer pre-caps; surface renders what it receives. */
  outputMetaByRun?: Record<string, OutputMeta | null>;
  onPlay: (runId: string) => void;
  onDownload: (runId: string) => void;
  onRefresh: () => void;
}
```

## 6. Component Anatomy

The component decomposes into presentational sub-parts (all within the same file, no separate surface imports per AES201 row 13):

- `GalleryShell` — outer frame (header + body).
- `FeaturedRenderCard` — large card for the featured render (16/10 aspect media, metadata chip row, play/download actions).
- `RenderCard` — individual card: thumbnail media, duration badge, title, metrics (fps, dimensions, size, layers), play/download icon buttons.
- `RecentRendersGrid` — responsive grid of recent render cards.
- `GalleryEmpty` — empty state illustration + hint.
- `GalleryLoading` — skeleton/loading state.
- `GalleryError` — error state with retry action.

## 7. Token Usage

Gallery surfaces consume the shared dark design system in `packages/shared/common/styles.css` (`--pt-*` tokens, `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` glassmorphism classes, `.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` layout helpers). Gallery does NOT add its own local tokens or override shared `:root` tokens — it references `--pt-*` custom properties via the `@shared/common` alias (utility import allowed per AES201 row 13) and never duplicates or redefines shared tokens locally (AES305 respected).

Token map consumed by gallery surfaces (all defined in `packages/shared/common/styles.css`):

| Token group | `--pt-*` tokens |
|-------------|-----------------|
| Surfaces | `--pt-surface-lowest` / `--pt-surface-dim` / `--pt-surface-low` / `--pt-surface-container` / `--pt-surface-high` / `--pt-surface-highest` / `--pt-surface-bright` |
| Brand | `--pt-primary` / `--pt-primary-container` / `--pt-on-primary` / `--pt-secondary` / `--pt-secondary-container` / `--pt-tertiary` / `--pt-tertiary-container` |
| Semantic | `--pt-error` / `--pt-error-container` |
| Strokes | `--pt-outline` / `--pt-outline-variant` |
| Text | `--pt-on-surface` / `--pt-on-surface-variant` / `--pt-on-surface-dim` / `--pt-muted` |
| Background | `--pt-background` / `--pt-on-background` |
| Typography | `--pt-font-sans` / `--pt-font-mono` |
| Type scale | `--pt-text-headline-xl` / `--pt-text-headline-lg` / `--pt-text-headline-md` / `--pt-text-headline-sm` / `--pt-text-body-lg` / `--pt-text-body-md` / `--pt-text-body-sm` / `--pt-text-label-md` / `--pt-text-label-sm` / `--pt-text-code-path` / `--pt-text-timecode` |
| Radius | `--pt-radius-sm` / `--pt-radius` / `--pt-radius-md` / `--pt-radius-lg` / `--pt-radius-xl` / `--pt-radius-full` |
| Spacing | `--pt-gutter` / `--pt-margin` / `--pt-space-xs` / `--pt-space-sm` / `--pt-space-md` / `--pt-space-lg` / `--pt-space-xl` |
| Touch target | `--pt-touch-target` |
| Breakpoints | `--pt-breakpoint-compact` / `--pt-breakpoint-field-laptop` / `--pt-breakpoint-studio-desktop` |
| Motion | `--pt-duration-fast` / `--pt-duration-base` / `--pt-ease` |

Fonts: Inter (sans) + JetBrains Mono (mono), loaded via the root `index.html`/Vite.

## 8. CSS Class Mapping

| Class | Element | Token ref |
| ----- | ----- | --------- |
| `.gallery` | root section | `--pt-background`, `--pt-on-surface` |
| `.gallery__header` | top header | `--pt-surface-dim`, `--pt-outline-variant`, backdrop blur, border-bottom |
| `.gallery__title` | "GALLERY" headline | `--pt-text-headline-sm`, uppercase, tracking-wider |
| `.gallery__count` | completed count badge | `--pt-font-mono`, label-sm, `--pt-surface-lowest` bg |
| `.gallery__featured` | featured render card section | `--pt-radius-lg`, shadow |
| `.gallery__media` | video/poster media wrapper | 16/10 aspect, overflow-hidden, rounded |
| `.gallery__duration` | duration overlay badge | bottom-left, `--pt-font-mono`, code-path |
| `.gallery__meta` | metadata chip row | flex wrap, `--pt-font-mono` |
| `.gallery__recent` | recent renders heading | `--pt-text-body-md`, uppercase |
| `.gallery__grid` | recent renders grid | responsive grid-cols |
| `.gallery__card` | single render card | `--pt-radius-md`, hover lift, border |
| `.gallery__empty` / `.gallery__loading` / `.gallery__error` | state panels | centered, muted/`--pt-error` color |

## 9. Responsive Behavior / Breakpoints

| Breakpoint | Label | Layout behavior |
| ---------- | ----- | --------------- |
| `< 1024px` | Compact/Mobile | Single column; dock collapses to icon-only; grid 1 col |
| `1024–1439px` | Field Laptop | Left tool palette 48px with labels; center canvas fluid; right inspector 280px; grid 2 cols |
| `>= 1440px` | Studio Desktop | Left tool palette 48px; center canvas fluid; right inspector 360px; grid 3 cols |

Media aspect ratio locked to 16/10.

## 10. States

| State | Trigger | Render |
| ----- | ----- | ----- |
| empty | `snapshot.result === null` && no recent runs | `GalleryEmpty`: illustration + "No completed renders yet" hint |
| loading | `snapshot.starting === true` or `snapshot.progress !== null && !terminal` | `GalleryLoading`: skeleton cards + spinner |
| error | `snapshot.error !== null` | `GalleryError`: error code/message + retry button (`onRefresh`) |
| loaded | `snapshot.result !== null` && terminal | `GalleryShell` with featured + recent grid |

## 11. Data Flow

```text
API (GET /api/renders/{id}, /api/renders/{id}/output/meta)
      ↓ (RunResult, OutputMeta)
DashboardSnapshot (Taxonomy VO)  ──►  surface_gallery_component.tsx  ──►  DOM
      (props: snapshot, featuredRun, recentRuns, outputMetaByRun)
```

The composition root (shell/root container) computes derived values (which run is featured, which are recent, terminal filtering) and passes them as props. The surface only formats and displays.

## 12. API / Interface Changes

No new API endpoints. The surface consumes existing Taxonomy VOs already exposed through `DashboardSnapshot`:

- `RunResult`: `run_id`, `state`, `input_path`, `video_path`, `total_frames`, `fps`, `error`.
- `OutputMeta`: `available`, `path`, `size_bytes`/`size`, `content_type`.
- `RunHandle`: `run_id`, `state`, `input_path`.
- `DashboardSnapshot`: Taxonomy view-model VO containing `result`, `outputMeta`, `run`, `progress`, `error`, `starting`, `busyAction`.

New surface props interface `GallerySurfaceProps` plus `GalleryRenderCard` display model. Callbacks `onPlay`, `onDownload`, `onRefresh` are prop-typed `(runId: string) => void` / `() => void`, implemented by the composition root.

## 13. Data Model Changes

No new Taxonomy VOs or Contract types are required. The surface reuses:

- `taxonomy_shared_api_vo.ts`: `DashboardSnapshot`, `RunResult`, `OutputMeta`, `RunHandle`, `ProgressSnapshot`.
- `taxonomy_shared_state_constant.ts`: `TERMINAL_STATES`, `IDLE_STATE`, `DashboardState`.

Migration strategy: none (read-only surface over existing data).

## 14. Alternatives Considered

### Alternative 1: Dedicated `GalleryRun` Taxonomy VO + new Contract protocol

Define a new `taxonomy_gallery_run_vo.ts` VO and a `contract_gallery_protocol.ts` protocol, with a capabilities implementation that queries completed renders from the API.

**Verdict:** Rejected for now — surface consumes existing `DashboardSnapshot`/`RunResult`/`OutputMeta`; revisit when gallery becomes a write-capable feature.

### Alternative 2: Surface imports `IDashboardAggregate` directly

The surface imports `contract_dashboard_aggregate.ts` and calls `execute()` for gallery operations.

**Verdict:** Rejected — hard AES violation (AES201 row 13 forbids `contract` import for `surface(component|view|layout)`; AES406 sub-check 3 forbids direct domain/contract calls from passive surface). Surface reads `DashboardSnapshot` from Taxonomy only.

### Alternative 3: Single monolithic card component (no featured/recent split)

Render all renders in one uniform grid, no featured spotlight.

**Verdict:** Rejected — reference requires featured + recent split.

## 15. Security & Privacy Considerations

- **Path disclosure:** `video_path`, `input_path`, and `path` from `RunResult`/`OutputMeta` are internal filesystem paths. The surface renders them as display text only; it never constructs file URLs or initiates downloads directly (download is via `onDownload` callback routed by the composition root through the API `GET /api/renders/{id}/output`). Risk: LOW.
- **Run ID exposure:** `run_id` is displayed in UI and passed to callbacks. Opaque identifier; no PII. Risk: LOW.
- **Error rendering:** `snapshot.error.code`/`message` are rendered verbatim in `GalleryError`. No HTML injection surface (React escapes text); code shown in `<code>`. Risk: LOW.
- **No auth in surface:** Auth/tenancy (P3) handled by hosted profile; this surface is local-profile only and receives already-scoped data. Risk: N/A.

## 16. Observability

- No logging/metrics inside the surface (passive surface, no business logic).
- The composition root instruments `onPlay`/`onDownload`/`onRefresh` callbacks (e.g., analytics events `gallery.play`, `gallery.download`, `gallery.refresh`).
- Accessibility: cards use `aria-label` for play/download buttons; duration badge uses `aria-label="Duration"`; empty/loading/error states use `role="status"` / `role="alert"`; focus management delegated to composition root.

## 17. Rollout Plan

- Feature flag: none (local-profile surface, gated by route registration in shell).
- Staged rollout: PR 1 adds surface file + design doc; PR 2 wires surface into shell route (`/gallery`); PR 3 adds tests.
- Rollback: remove route registration and surface file; no data migration (stateless read-only surface).

## 18. References

| Artifact | Purpose | Link |
| ------ | ------- | ---- |
| PRD | Business goals, user stories, scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer boundaries, AES rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| Taxonomy VOs | DashboardSnapshot, RunResult, OutputMeta, RunHandle, ProgressSnapshot | packages/shared/api/taxonomy_shared_api_vo.ts |
| Taxonomy state constants | TERMINAL_STATES, IDLE_STATE, DashboardState | packages/shared/api/taxonomy_shared_state_constant.ts |
| Shared styles | Design tokens (colors, spacing, radius) | packages/shared/common/styles.css |
| Existing surface patterns | Input, progress, output, run surfaces | packages/{input,progress,output,run}/src/ |
| Reference gallery HTML | Obsidian Glass GLASSMORPISM visual treatment | /home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/galeri_obsidian_glass_studio_edition/code.html |
| Shell layout surface | Dock-and-workspace layout pattern | packages/shell/surfaces/surface_shell_layout.tsx |

## 19. Open Questions

1. `featuredRun` has NO default computed by the surface. The consumer (composition root) always decides which run is featured and passes it explicitly. If `featuredRun` is not provided, the surface renders empty/featured-only state (featured card area blank).
2. `recentRuns` and `outputMetaByRun` default to `[]` and `{}` respectively. The consumer pre-caps the list; the surface renders what it receives (no capping inside the surface).
3. Timecode format (`MM:SS` vs `H:MM:SS`) — formatted by a Utility or passed pre-formatted? (Recommend: pre-formatted by consumer/Utility to keep surface logic-free.)
4. Is the grid/list view toggle from the reference HTML in scope for P1? (Recommend: out of scope; grid only.)

## 20. Key Decisions

| Decision | Rationale |
| -------- | --------- |
| Surface file at `packages/gallery/src/surface_gallery_component.tsx`, role `component` (passive) | Matches AES102 suffix policy and the user-specified path. |
| Imports limited to Taxonomy + state constants + shared styles | AES201 row 13 for `surface(component/view/layout)`; avoids forbidden `contract`/`agent`/`capabilities` imports. |
| Surface consumes `DashboardSnapshot` from Taxonomy, not `IDashboardAggregate` from Contract | Prevents AES201 row 13 and AES406 sub-check 3 violations (no direct contract/domain calls). |
| Consumer computes featured/recent derivation; surface receives plain props | Enforces AES406 sub-check 2 (no active domain logic in passive surface). |
| Featured render + recent renders grid, matching reference HTML | Matches the Obsidian Glass GLASSMORPISM studio edition visual treatment. |
| Inter (UI) + JetBrains Mono (metrics/timecodes/paths) | Matches GLASSMORPISM spec and reference HTML font mapping (`font-body-*`, `font-code-path`, `font-headline-*`). |
| No new Taxonomy VOs/Contracts; reuse `RunResult`/`OutputMeta`/`DashboardSnapshot` | Keeps scope to surface-only design; no new agent/capability wiring required. |
| States: empty/loading/error/loaded, all prop-driven | Covers all lifecycle cases without surface-initiated fetching. |

## 21. PR Plan

### PR-1: Gallery surface file + design document

- **Title:** `feat(gallery): add surface_gallery_component.tsx (design-only)`
- **Affected files:**
  - `packages/gallery/src/surface_gallery_component.tsx` (new — surface file, props interface, component anatomy, token/CSS class mapping, states; no implementation logic)
  - `packages/gallery/DESIGN.md` (new — copied from this merged design doc section 5)
  - `packages/gallery/BACKLOG.md` (new — gallery feature backlog derived from this design doc)
- **Dependencies:** `packages/shared/api/taxonomy_shared_api_vo.ts`, `packages/shared/api/taxonomy_shared_state_constant.ts`, `packages/shared/common/styles.css`
- **Description:** Adds the passive gallery surface file with `GallerySurfaceProps`, component anatomy (FeaturedRenderCard, RecentRendersGrid, RenderCard, state panels), GLASSMORPISM token usage, CSS class mapping, responsive breakpoints, and empty/loading/error/loaded states. No business logic, no domain calls, no bypass comments. Design documents only — no tests, no route wiring.

### PR-2: Gallery route wiring into shell

- **Title:** `feat(gallery): wire gallery surface into shell route /gallery`
- **Affected files:**
  - `packages/shell/surfaces/surface_shell_layout.tsx` (add gallery route/slot)
  - `packages/gallery/src/surface_gallery_component.tsx` (consume, already created in PR-1)
- **Dependencies:** PR-1
- **Description:** Composition root derives featured/recent runs from `DashboardSnapshot`, passes them as props to the surface, and implements `onPlay`/`onDownload`/`onRefresh` callbacks routed through the API client. Surface remains passive.

### PR-3: Gallery tests

- **Title:** `test(gallery): add integration tests for gallery surface states`
- **Affected files:**
  - `packages/gallery/tests/integration_gallery.test.tsx` (new)
- **Dependencies:** PR-1, PR-2
- **Description:** Tests empty/loading/error/loaded states, responsive grid class mapping, and prop rendering. Mirrors `packages/output/tests/integration_output_download.test.tsx` pattern.

**End of PR Plan.**
