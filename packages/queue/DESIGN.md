# DESIGN — Queue Surface

> Visual and interaction contract for `packages/queue/src/surface_queue_component.tsx`.
> Audience: designers, surface engineers, TUI developers.
> Condition: [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) + [ARCHITECTURE.md](../../ARCHITECTURE.md) + [AGENTS.md](../../AGENTS.md)
> Scope: `packages/queue/` — passive `surface:component` render queue (active / queued / completed).

---

## Table of Contents

1. [Overview](#1-overview)
2. [Background & Motivation](#2-background--motivation)
3. [Goals & Non-Goals](#3-goals--non-goals)
4. [Design Requirements](#4-design-requirements)
5. [API / Interface Changes](#5-api--interface-changes)
6. [Data Model Changes](#6-data-model-changes)
7. [Alternatives Considered](#7-alternatives-considered)
8. [Security & Privacy Considerations](#8-security--privacy-considerations)
9. [Observability](#9-observability)
10. [Rollout Plan](#10-rollout-plan)
11. [References](#11-references)
12. [Revision Summary](#12-revision-summary)
13. [Open Questions](#13-open-questions)
14. [Key Decisions](#14-key-decisions)
15. [PR Plan](#15-pr-plan)

---

## 1. Overview

PSD Timelapse converts PSD layer trees into MP4 renders through a sequential pipeline (Scripting → Animator → Compositor → Renderer). The Web UI is organized as vertical feature units under `packages/`: `shared/`, `shell/`, `input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`. There is no render-queue surface yet.

**Current state.** The web UI surfaces are task panels (`input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`) plus the dashboard shell (`shell/`). None render a multi-item render queue with active/queued/completed sections. `packages/queue/` does not exist; there is no `FRD.md`, `BACKLOG.md`, `DESIGN.md`, or `src/surface_queue_component.tsx`. The root Vite entry (`packages/root_web_main_entry.ts`) mounts the dashboard `App` directly; there is no queue route, no queue package, and no `@queue` alias.
10→
**Pain points.** Operators have no single surface showing active + queued + completed renders together; state is scattered across `run/` (start), `progress/` (bar), `output/` (download). The reference glassmorphism queue design exists only as static HTML; there is no React surface contract, token map, or AES-governed component inventory to implement it against. AES rules (AES101–AES103 naming, AES201 import matrix, AES406 surface role, AES506 orphan, AES703 surface folder purity, AES705 member-root placement) are not applied to any queue surface because none exists.

**Proposed solution.** Create `packages/queue/` as a surface-dominated feature unit with `src/surface_queue_component.tsx` (passive `component` role), a `tests/` tree, and the standard doc trio (`FRD.md`, `BACKLOG.md`, `DESIGN.md`). The queue surface is passive: it receives queue state (active run, queued items, completed items) and action callbacks purely through props, renders the glassmorphism UI, and translates user gestures into architectural action callbacks — no business logic, no orchestration (AES406). It wires into the shell/layout via the `React.ReactNode` slot pattern already used by `surface_shell_layout.tsx`, and into root entries through a `@queue` Vite alias + tsconfig path. Because PRD `PR-PSD-005` enforces one active render at a time and no backend queue or multi-job list API exists before PR-2, the surface explicitly scopes itself to render empty/placeholder queued/completed lists until a backend queue exists (Issue 1).

## 2. Background & Motivation

**Current state.** The web UI surfaces are task panels (`input/`, `config/`, `run/`, `progress/`, `errors/`, `output/`) plus the dashboard shell (`shell/`). None of them render a multi-item render queue with active/queued/completed sections. `packages/queue/` does not exist; there is no `FRD.md`, `BACKLOG.md`, `DESIGN.md`, or `src/surface_queue_component.tsx`. The root Vite entry (`packages/root_web_main_entry.ts`) mounts the dashboard `App` directly; there is no queue route, no queue package, and no `@queue` alias.
20→
**Pain points.** Operators have no single surface showing active + queued + completed renders together; state is scattered across `run/` (start), `progress/` (bar), `output/` (download). The reference glassmorphism queue design exists only as static HTML; there is no React surface contract, token map, or AES-governed component inventory to implement it against. AES rules (AES101–AES103 naming, AES201 import matrix, AES406 surface role, AES506 orphan, AES703 surface folder purity, AES705 member-root placement) are not applied to any queue surface because none exists.

**Proposed solution.** Create `packages/queue/` as a surface-dominated feature unit with `src/surface_queue_component.tsx` (passive `component` role), a `tests/` tree, and the standard doc trio (`FRD.md`, `BACKLOG.md`, `DESIGN.md`). The queue surface is passive: it receives queue state and action callbacks purely through props, renders the glassmorphism UI, and translates user gestures into architectural action callbacks — no business logic, no orchestration (AES406). It wires into the shell/layout via the `React.ReactNode` slot pattern already used by `surface_shell_layout.tsx`, and into root entries through a `@queue` Vite alias + tsconfig path.

## 3. Goals & Non-Goals

#### DS-QUEUE-007 Goals

1. Deliver an AES-compliant component contract for `packages/queue/src/surface_queue_component.tsx`, mapped to the `surface` layer prefix, `queue` concern, `component` role suffix (AES101/102).
2. Publish a glassmorphism design-token map (PRD palette → CSS custom properties / class map) covering colors, typography, rounded, spacing, and breakpoints (Studio Desktop / Field Laptop / Compact).
3. Define component breakdown: Queue shell, QueueHeader, ActiveProcessing card, QueuedItem list, CompletedItem grid, progress/telemetry sub-parts.
30→4. Define AES import compliance: surface(component) may import taxonomy + contract(aggregate) + utility; forbidden: agent, contract(protocol), capabilities, surface(hook|store|router|page|controller|command|entry|action|screen), root (AES201 row 13).
5. Define state flow: surface reflects queue state purely via props; no business logic; action callbacks cross the boundary to the consumer.
6. Wire integration point into `surface_shell_layout.tsx` slot pattern and root entries (`root_web_main_entry.ts`, `root_config_vite_entry.ts`, `root_tsconfig_entry.json`).
7. Define accessibility (44px touch targets, ARIA, keyboard nav, reduced motion) and breakpoints.
8. Map every surface file to test prefixes (contract_/unit_/integration_/smoke_/e2e_/acceptance_) per AES103/AES704.

#### DS-QUEUE-008 Non-Goals

- No implementation of component bodies (JSX/CSS beyond type sketches).
- No business logic or orchestration inside the surface (AES406 sub-check 2).
40→- No new taxonomy VOs unless queue state must be persisted; queued/completed items are surface-local prop types in this design.
- No Python API changes; queue surface reads state already exposed by `DashboardSnapshot` (`RunHandle`, `ProgressSnapshot`).
- No hosted-profile concerns (auth/tenant/jobs) — queue is local-profile only.
- No animation beyond CSS transitions/hover states implied by the reference.

## 4. Design Requirements

#### DS-QUEUE-001 — Passive surface contract

The surface must be passive per AES406: it consumes queue state and action callbacks exclusively through props, renders the glassmorphism UI, and translates UI gestures into architectural action callbacks. It carries no business logic, no orchestration, and no active domain logic.

#### DS-QUEUE-002 — AES import boundary

`surface_queue_component.tsx` may import only taxonomy (`RunHandle`, `ProgressSnapshot`), optionally contract(aggregate) (`IDashboardAggregate`), and utility. It must not import agent, contract(protocol), capabilities, surface(hook|store|router|page|controller|command|entry|action|screen), or root modules (AES201 row 13).

#### DS-QUEUE-003 — Data source scoping

`QueuedItem[]` and `CompletedItem[]` are surface-local readonly prop types. Until a backend queue exists (PRD `PR-PSD-005` enforces one active render at a time), the surface renders empty/placeholder queued and completed lists. No `DashboardSnapshot` field or `IDashboardAggregate` operation for a multi-job queue list is added in this design.

#### DS-QUEUE-004 — Nullable output path

`CompletedItem.outputPath` must be optional (`outputPath?: string`) to reflect `RunResult.video_path: string | null`; the Download button is disabled when null.
50→
#### DS-QUEUE-005 — No timecode without fps

`ProgressSnapshot` has no timecode/duration/fps field. The surface must not compute estimated remaining time; it shows only `current / total` frames plus `progress.message`. Timecode derivation is possible only if fps is passed as an additional prop.

#### DS-QUEUE-006 — AES610 heading compliance

Overview and Reference sections contain no H3 headings. Any Design Requirements headings are DS-prefixed H4s (DS-QUEUE-001 … DS-QUEUE-024).

#### DS-QUEUE-009 — Package structure

```
packages/queue/
├── FRD.md                      # feature spec (FR-QUEUE-*)
├── BACKLOG.md                  # task tracking
├── DESIGN.md                   # this document
├── src/
│   └── surface_queue_component.tsx   # surface:component (passive), main export
60→└── tests/
    ├── contract_queue_tokens.test.ts
    ├── unit_queue_component.test.tsx
    ├── integration_queue_layout.test.tsx
    ├── smoke_queue_boot.test.tsx
    ├── e2e_queue_interaction.test.tsx
    └── acceptance_queue_render_flow.test.tsx
```

No per-package `package.json` (matches existing units: `packages/run/`, `packages/config/` have none; root `packages/package.json` owns the workspace).

#### DS-QUEUE-010 — AES role & suffix mapping (AES101/102)

File stem: `surface_queue_component.tsx` → layer `surface`, concern `queue`, role `component`. All-lowercase, 3 underscore-separated words → AES101 compliant. `component` is an AES102-allowed surface suffix.

| File | AES layer | Concern | Role (suffix) | AES201 row | Passive/Smart |
|------|-----------|---------|---------------|------------|---------------|
| `src/surface_queue_component.tsx` | surface | queue | component | row 13 | passive |

The surface is **passive** per AES406: it carries no business logic, no orchestration, and no active domain logic. It consumes data and handlers via props and translates UI gestures into architectural action callbacks (AES406 purpose: "translates [user interaction] into architectural actions").
70→
#### DS-QUEUE-011 — AES import-boundary compliance (AES201 row 13)

Scope: `surface(component|view|layout)`.

- **Allowed:** `taxonomy`, `contract(aggregate)`, `utility`, plus other `surface(component|view|layout)` files.
- **Forbidden:** `agent`, `contract` (protocol), `capabilities`, `surface(command|controller|page|entry|hook|store|action|screen|router)`, `root`.
- **Mandatory:** none.

`surface_queue_component.tsx` imports only:
80→- `react` (types/jsx) — framework, not an architectural layer; exempt.
- `../../shared/api/taxonomy_shared_api_vo.ts` (`RunHandle`, `ProgressSnapshot`) — taxonomy, allowed (row 13).
- Optionally `../../shared/api/contract_dashboard_aggregate.ts` (`IDashboardAggregate`) — contract(aggregate), allowed (row 13).
- Optionally `../../shared/src/shell/utility_*` — utility, allowed (row 13).
- `../../shared/common/styles.css` — CSS side-effect import for tokens; allowed (utility-adjacent, no architectural layer violation).

It does **not** import any `surface_*hook/store/router/page/controller/command/entry`, `contract_*protocol`, `capabilities_*`, `agent_*`, or root modules → AES201 row 13 compliant, AES205 (no cycles) compliant.

#### DS-QUEUE-012 — Component composition tree (Mermaid)

90→```mermaid
graph TD
    ROOT[root_web_main_entry.ts<br/>root layer<br/>mounts #root]
    SHELL[surface_shell_layout.tsx<br/>surface:layout<br/>slot pattern]
    Q[surface_queue_component.tsx<br/>surface:component<br/>passive]
    QH[QueueHeader<br/>internal sub-component]
    QA[ActiveProcessing card<br/>internal sub-component]
    QL[QueuedItem list<br/>internal sub-component]
    QC[CompletedItem grid<br/>internal sub-component]
    QB[progress bar + telemetry<br/>internal sub-component]
    TOK[packages/shared/common/styles.css<br/>glass tokens (.panel, custom props)]
    ROOT --> SHELL
    SHELL --> Q
    Q --> QH
    Q --> QA
    Q --> QL
    Q --> QC
    QA --> QB
    Q --> TOK
    QH --> TOK
    QL --> TOK
    QC --> TOK
    QA --> TX
    QL --> TX
    QC --> TX

    style ROOT fill:#0f141b,color:#dee2ec
    style Q fill:#1b2027,color:#a2c9ff
    style SHELL fill:#252a32,color:#dee2ec
    style TOK fill:#30353d,color:#c0c7d4
    style TX fill:#090f15,color:#dee2ec
```

Queue shell composes five internal sub-components (all defined in the same file or as nested functions; none are separately importable surface files — they are implementation details of `surface_queue_component.tsx`, keeping AES506 orphan surface count to one).

#### DS-QUEUE-013 — Glassmorphism design-token map

100→Queue surfaces consume the shared dark design system in `packages/shared/common/styles.css` (`--pt-*` tokens, `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` glassmorphism classes, `.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` layout helpers). This is the single source of truth for all four web pages (homepage, studio, gallery, queue). Queue does NOT add its own local tokens or override shared `:root` tokens — it references `--pt-*` custom properties via the `@shared/common` alias (utility import allowed per AES201 row 13) and never duplicates or redefines shared tokens locally (AES305 respected).

Token map consumed by queue surfaces (all defined in `packages/shared/common/styles.css`):

| Token group | `--pt-*` tokens | Value |
|-------------|-----------------|-------|
| Surfaces | `--pt-surface-lowest` / `--pt-surface-dim` / `--pt-surface-low` / `--pt-surface-container` / `--pt-surface-high` / `--pt-surface-highest` / `--pt-surface-bright` | `#0f141b` / `#0a0d14` / `#111721` / `#1b2027` / `#252a32` / `#30353d` / `#2e3b50` |
110→| Brand | `--pt-primary` / `--pt-primary-container` / `--pt-on-primary` / `--pt-secondary` / `--pt-secondary-container` / `--pt-tertiary` / `--pt-tertiary-container` | `#a2c9ff` / `#58a6ff` / `#00315c` / `#d8baff` / `#5d2d9c` / `#acc7ff` / `#6fa2ff` |
| Semantic | `--pt-error` / `--pt-error-container` | `#ffb4ab` / `#93000a` |
| Strokes | `--pt-outline` / `--pt-outline-variant` | `#8b919d` / `#414752` |
| Text | `--pt-on-surface` / `--pt-on-surface-variant` / `--pt-on-surface-dim` / `--pt-muted` | `#dee2ec` / `#c0c7d4` / `#94a3b8` / `#64748b` |
| Background | `--pt-background` / `--pt-on-background` | `#0f141b` / `#dee2ec` |
| Typography | `--pt-font-sans` / `--pt-font-mono` | Inter / JetBrains Mono |
120→| Type scale | `--pt-text-headline-xl` / `--pt-text-headline-lg` / `--pt-text-headline-md` / `--pt-text-headline-sm` / `--pt-text-body-lg` / `--pt-text-body-md` / `--pt-text-body-sm` / `--pt-text-label-md` / `--pt-text-label-sm` / `--pt-text-code-path` / `--pt-text-timecode` | 2.5rem/1.1 / 1.875rem/1.2 / 1.5rem/1.25 / 1.25rem/1.3 / 1rem/1.6 / 0.875rem/1.5 / 0.75rem/1.5 / 0.875rem/1.4 / 0.75rem/1.4 / 0.75rem/1.5 / 0.75rem/1.5 |
| Radius | `--pt-radius-sm` / `--pt-radius` / `--pt-radius-md` / `--pt-radius-lg` / `--pt-radius-xl` / `--pt-radius-full` | 0.125rem / 0.25rem / 0.375rem / 0.5rem / 0.75rem / 9999px |
| Spacing | `--pt-gutter` / `--pt-margin` / `--pt-space-xs` / `--pt-space-sm` / `--pt-space-md` / `--pt-space-lg` / `--pt-space-xl` | 0.75rem / 1rem / 0.25rem / 0.5rem / 0.75rem / 1rem / 1.5rem |
| Touch target | `--pt-touch-target` | 44px |
| Breakpoints | `--pt-breakpoint-compact` / `--pt-breakpoint-field-laptop` / `--pt-breakpoint-studio-desktop` | 0 / 1024px / 1440px |
| Motion | `--pt-duration-fast` / `--pt-duration-base` / `--pt-ease` | 0.2s / 0.3s / cubic-bezier(0.16, 1, 0.3, 1) |

Glassmorphism classes (used identically across all four pages):
- `.pt-glass` — backdrop-blur glass (blur 20px, border rgba(255,255,255,0.08))
130→- `.pt-glass-card` — glass card (linear-gradient surface, blur 16px)
- `.pt-glass-elevated` — elevated glass (stronger shadow)

Layout helpers (used by the queue shell):
- `.pt-shell` — dark shell (`--pt-surface-lowest`, `--pt-on-surface`, `--pt-font-sans`)
- `.pt-header` — fixed 4rem header (z-50, backdrop-blur)
- `.pt-main` — main content with `padding-top: 4rem` header offset
- `.pt-grid` — responsive grid (1 col / 2 col @1024px / 3 col @1440px)

Fonts: Inter (sans) + JetBrains Mono (mono), matching reference `<link>` imports; loaded via the root `index.html`/Vite.

#### DS-QUEUE-014 — Component props contract

`surface_queue_component.tsx` exports `QueueSurfaceProps` and one render function `QueueSurface`. All data flows in via props; all actions flow out via callbacks.

```ts
// surface_queue_component.tsx — surface:component (passive), AES201 row 13
import type {
  ProgressSnapshot,
  RunHandle,
} from "../../shared/api/taxonomy_shared_api_vo";

/** Surface-local view-model types (not persisted taxonomy VOs). */
export interface QueuedItem {
  readonly id: string;          // stable queue key / run_id
  readonly inputPath: string;   // full filesystem path (basename extracted for display — Issue 8)
  readonly sizeBytes?: number;  // optional until backend queue provides it — Issue 2
  readonly position: number;    // 1-based queue ordinal (01, 02…)
}

export interface CompletedItem {
  readonly id: string;
  readonly inputPath: string;   // source PSD name (full path; basename extracted for display)
  readonly outputPath?: string; // rendered MP4 path; undefined/null when not yet available — Issue 6
  readonly sizeBytes?: number;  // sourced from OutputMeta.size_bytes keyed by run_id — Issue 2
  readonly durationSeconds: number;
}

export interface QueueSurfaceProps {
  /** Active render: RunHandle + current progress snapshot. null when idle. */
  readonly active: { run: RunHandle | null; progress: ProgressSnapshot | null };
  /** Queued renders awaiting start. Empty/placeholder until backend queue exists — Issue 1. */
  readonly queued: readonly QueuedItem[];
  /** Completed renders ready for download. Empty/placeholder until backend queue exists — Issue 1. */
  readonly completed: readonly CompletedItem[];
  /** Action callbacks — implemented by the consumer (root/smart surface) which
   *  owns the contract aggregate. The surface only translates gestures.
   *  Scoped to onPause/onCancel; onPromote/onDownload deferred — Issue 3. */
  readonly onPause: (runId: string) => void;
  readonly onCancel: (runId: string) => void;
  readonly ariaLabelActive?: string;
  readonly ariaLabelQueued?: string;
  readonly ariaLabelCompleted?: string;
}

export function QueueSurface(props: QueueSurfaceProps): JSX.Element;
```

Active run mapping to the reference card:
- `active.run.run_id`, `active.run.state` → "PROCESSING" chip
- `active.progress.percent` → progress bar width (0–100)
- `active.progress.current` / `active.progress.total` → "Frame N / M"
- `active.progress.message` → telemetry message (no estimated remaining time — Issue 4)
- `active.run.input_path` → filename + size (basename extracted from full path for display — Issue 8; sizeBytes optional — Issue 2)

#### DS-QUEUE-015 — Component breakdown

All sub-components are passive presentation units nested inside `surface_queue_component.tsx` (or as adjacent non-exported helpers). None are separate `surface_*` files, so AES506 applies to the single `surface_queue_component.tsx` file (imported by its consumer → not orphan).

**QueueHeader** (shell header slot):
- Header fixed header (`.pt-header`, `.pt-glass`), `h-14`, `px-6`, `z-30`, `fixed top-0`.
- Brand: `TIMELAPSE STUDIO` (Inter bold, tracking-wide), icon `motion_photos_on`.
- Center nav pills: Home / Studio / Queue (active, with count badge) / Gallery.
- User profile: avatar initials + name, font-mono plan label.
- Queue status pill: animated dot + "N Active" (from `active.run !== null`).

**Queue shell** (`QueueSurface` root):
- `<main>` with `pt-[headerHeight]` offset, `max-w-[1240px]`, `mx-auto`, `overflow-y-auto`, dark `bg-[#070a0e]`.
- Ambient orbs (decorative, `pointer-events-none`, blur).
- RENDER QUEUE header: `layers` icon + `RENDER QUEUE` (uppercase, bold) + "1 Active" pill.
- "Add PSD" button (primary white glass).
- Three sections in document order: Active Processing → Queued → Completed.

**ActiveProcessing card** (`.pt-glass-card`, `rounded-2xl`, `p-5`):
- Top border glow highlight.
- Header: processing dot + "PROCESSING" chip + percent + "~8s left" removed — telemetry shows frames only now (Issue 4).
- Thumbnail: fixed aspect, `grayscale contrast-125`, size badge overlay (e.g. "148.2 MB").
- Detail row: filename (truncate, basename of input_path — Issue 8), resolution chip ("1080p"), Pause / Cancel buttons (`.pt-glass`, 44px touch target, Material Symbols `pause`/`close`).
- Progress bar: `h-2`, `bg-black/50`, rounded-full, progress fill (box-shadow, `--pt-ease` easing), transition width.
- Telemetry row: "Frame 428 / 668" and `progress.message` (JetBrains Mono, font-mono, text-xs). No estimated remaining time.

**QueuedItem list** (empty/placeholder until backend queue — Issue 1):
- Section header: `hourglass_top` icon + "QUEUED" + optional "View All".
- Each row: `.pt-glass`, `rounded-xl`, `px-3.5 py-3`, hover `border-white/20`, `transition-all`, `group`.
- Position badge ("01", "02…") font-mono, Ps icon chip (`bg-white/10 border-white/15`), filename + size (font-mono text-xs), size pill, Play / Remove buttons (`.pt-glass`, 44px touch target). Play/Remove deferred — no aggregate op yet (Issue 3).

**CompletedItem grid** (empty/placeholder until backend queue — Issue 1):
- Section header: `check_circle` icon + "COMPLETED" + "View All →" link.
- Grid: `grid-cols-1 md:grid-cols-2 gap-3.5` (breakpoint-driven).
- Each card: `.pt-glass-card`, `rounded-xl`, `p-3.5`, hover `border-white/25`, flex `items-center justify-between`.
- Thumbnail `w-12 h-12`, grayscale, opacity hover; filename + size font-mono; Download button (`download`, `.pt-glass`, primary text) disabled when `outputPath` is undefined/null (Issue 6).

#### DS-QUEUE-016 — State flow (passive surface, AES406)

```
Consumer (root entry / smart surface, owns IDashboardAggregate)
   │ provides props:
   │   active = { run: RunHandle, progress: ProgressSnapshot }
   │   queued: QueuedItem[], completed: CompletedItem[]
   │   onPause/onCancel callbacks (onPromote/onDownload deferred — Issue 3)
   ▼
surface_queue_component.tsx (passive, renders only)
   │ translates gestures:
   │   click Pause  → onPause(runId)
   │   click Cancel → onCancel(runId)
   │   click Play/Remove/Download → deferred placeholder, no-op until aggregate ops exist
   ▼
Consumer handles via contract aggregate (IDashboardAggregate.execute / API client)
```

The surface computes **no** derived state: `runActive`, `percent`, terminal classification all come from props (or taxonomy helpers `TERMINAL_STATES`/`IDLE_STATE` if imported for display). The surface is a pure function of its props — consistent with `ProgressPanel` and `RunControls` which receive `ctrl`/snapshots and render only.

#### DS-QUEUE-017 — AES import compliance detail

`surface_queue_component.tsx` imports only:
- `react` (types/jsx) — framework, exempt.
- `../../shared/api/taxonomy_shared_api_vo` (`RunHandle`, `ProgressSnapshot`) — taxonomy, allowed (row 13).
- Optionally `../../shared/api/contract_dashboard_aggregate` (`IDashboardAggregate`) — contract(aggregate), allowed (row 13).
- Optionally `../../shared/src/shell/utility_*` — utility, allowed (row 13).
- `../../shared/common/styles.css` — CSS side-effect import for tokens; allowed.

It does **not** import any `surface_*hook/store/router/page/controller/command/entry`, `contract_*protocol`, `capabilities_*`, `agent_*`, or root modules → AES201 row 13 compliant, AES205 (no cycles) compliant.

#### DS-QUEUE-018 — Integration into shell/layout (slot pattern)

`surface_shell_layout.tsx` (`App`) accepts `React.ReactNode` slots (`statusSlot`, `inputSlot`, `configSlot`, `runSlot`, `progressSlot`, `outputSlot`, `errorSlot`). The queue surface integrates by adding a `queueSlot: ReactNode` to `AppProps` (or by being mounted as a standalone route/section in `root_web_main_entry.ts`). Two integration options:

**Option A (slot):** Add `queueSlot` to `AppProps`; `root_web_main_entry.ts` renders `<QueueSurface .../>` into it; `App` renders `{queueSlot}` in the grid alongside existing panels. Consumer (root) assembles `DashboardSnapshot` + callbacks and passes them down. Minimal change to shell.

**Option B (standalone route):** `root_web_main_entry.ts` mounts `QueueSurface` behind a `#queue` route (or as a dedicated main section), independent of `App` slots. Root assembles props from `useDashboard` + `IDashboardAggregate` and passes handlers wired to `ctrl.execute`/API client.
Both keep `QueueSurface` passive; the consumer (root entry, root layer, AES201 row 10) owns the contract aggregate and action wiring. AES506: `surface_queue_component.tsx` is imported by its consumer → not orphan.

#### DS-QUEUE-019 — Breakpoints / responsive (PRD layout: Studio Desktop / Field Laptop / Compact)

| Breakpoint | Min | Max | Behavior |
|------------|-----|-----|----------|
| Compact | — | 1023px | Single-column completed grid, stacked queued rows, header nav pills collapse to overflow menu, thumbnail smaller |
| Field Laptop | 1024px | 1439px | 2-col completed grid, full nav pills visible, standard card sizes |
| Studio Desktop | 1440px | — | 2–3 col completed grid (reference uses md:grid-cols-2), full thumbnail, full telemetry |

Implemented via CSS custom properties + media queries in `shared/common/styles.css`, mirroring the existing `--pt-touch-target: 44px` pattern and the `.pt-grid` responsive helper. Breakpoints use `--pt-breakpoint-compact` / `--pt-breakpoint-field-laptop` / `--pt-breakpoint-studio-desktop` (0 / 1024px / 1440px).

#### DS-QUEUE-020 — File organization (AES703)

`packages/queue/` surface folder must contain:
- `DESIGN.md` (this document)
- `BACKLOG.md`
- `src/surface_queue_component.tsx` (only surface file in src/)
- Must NOT hold `capabilities_*`, `agent_*`, or `utility_*` files (AES703 surface folder purity).

Per AES705, `surface_queue_component.tsx` lives in `src/`, not in `packages/queue/` root.

#### DS-QUEUE-021 — Tests (AES103 prefixes + AES704)

`packages/queue/tests/`, flat, prefixed:

| Test file | Prefix | Covers |
|-----------|--------|--------|
| `contract_queue_tokens.test.ts` | contract_ | token map exports every palette/typography/radius/spacing/breakpoint token |
| `unit_queue_component.test.tsx` | unit_ | renders active/queued/completed sections from props |
| `integration_queue_layout.test.tsx` | integration_ | queue composes header + 3 sections, slots wired |
| `smoke_queue_boot.test.tsx` | smoke_ | queue boots and renders header + sections within 5s |
| `e2e_queue_interaction.test.tsx` | e2e_ | pause/cancel invoke callbacks (play/remove/download deferred — Issue 3) |
| `acceptance_queue_render_flow.test.tsx` | acceptance_ | end-to-end queue reflects run lifecycle states |

## 5. API / Interface Changes

- New Vite alias `@queue` → `packages/queue/src` in `packages/root_config_vite_entry.ts`.
- New tsconfig path `"@queue/*": ["queue/src/*"]` and include entries for `queue/src`, `queue/tests` in `packages/root_tsconfig_entry.json`.
- `packages/root_web_main_entry.ts`: add queue mount branch rendering `<QueueSurface>` with props assembled from `DashboardSnapshot` + `IDashboardAggregate` callbacks (option A slot or option B route).
- `packages/shell/surfaces/surface_shell_layout.tsx`: optional `queueSlot` addition to `AppProps` if option A.
- No changes to Python API, shared contracts/taxonomy, or existing surface packages.

## 6. Data Model Changes

None to taxonomy/contract. `QueueSurfaceProps` uses existing taxonomy types (`RunHandle`, `ProgressSnapshot`) plus surface-local view-model types (`QueuedItem`, `CompletedItem`) defined in the surface file. `CompletedItem.outputPath` is optional (`outputPath?: string`) and `sizeBytes` is optional (`sizeBytes?: number`) on both `QueuedItem` and `CompletedItem`. If queue state must persist or be shared across surfaces, `QueuedItem`/`CompletedItem` would be promoted to taxonomy VOs in `packages/shared/api/taxonomy_shared_api_vo.ts` per AES401/AES701.

## 7. Alternatives Considered

#### DS-QUEUE-022 — Alternative A: Put the queue surface inside `packages/shell/surfaces/`

**Description:** Reuse the existing shell surface folder for `surface_queue_component.tsx` instead of a new package.

**Trade-offs:**
- (+) No new package scaffolding; no new Vite alias/tsconfig entry.
- (−) Violates vertical slicing (AES702/AES705): shell is the dashboard frame, not a render queue; mixing concerns pollutes `shell/surfaces/`.
- (−) AES703 surface-folder purity: `shell/surfaces/` would hold a queue file unrelated to shell concern.

**Decision:** Rejected. New `packages/queue/` unit preserves vertical slicing.

#### DS-QUEUE-023 — Alternative B: Make `surface_queue_component.tsx` a smart surface that imports a store/hook for queue state

**Description:** Surface owns queue state via `surface_queue_store.ts` / `surface_queue_state_hook.ts` and polls the API itself.

**Trade-offs:**
- (+) Surface self-contained; no prop drilling from root.
- (−) AES201 row 13 forbids `surface(component)` from importing `surface(hook|store)` — import graph illegal.
- (−) AES406 sub-check 2: surface would carry active domain logic (polling, state classification) → passive-surface violation.
- (−) AES406: only smart surfaces may import utility; a component importing a store breaches role boundaries.

**Decision:** Rejected. Passive props-driven surface with consumer-owned callbacks.

#### DS-QUEUE-024 — Alternative C: Promote `QueuedItem`/`CompletedItem` to taxonomy VOs up front

**Description:** Define `QueuedItem`/`CompletedItem` in `packages/shared/api/taxonomy_shared_api_vo.ts` and have the surface import them.

**Trade-offs:**
- (+) Single source of truth; shareable across surfaces.
- (−) Queue list is ephemeral UI state, not a stable domain concept; premature taxonomy violates AES401 (taxonomy = stable domain language, free from technical/UI concerns).
- (−) Adds surface→taxonomy coupling for UI-shaped data that may change with the design.

**Decision:** Rejected for now. Surface-local prop types; promote to taxonomy only if queue state must persist or be shared.

## 8. Security & Privacy Considerations

- **Threat model:** Queue surface is a presentational boundary; it renders state and invokes callbacks. No JWT/cookies/auth in the surface itself (consistent with `integration_shell_status.test.tsx` "sends no authorization or cookie headers").
- **Auth:** No authentication boundary in the surface. Action callbacks (`onCancel`, etc.) are invoked by the consumer which enforces authorization via the contract aggregate / API client.
- **Data handling:** No form inputs; all text is static or from `RunHandle`/`ProgressSnapshot`/`QueuedItem`/`CompletedItem` props. No `dangerouslySetInnerHTML`; filenames are rendered as text (XSS surface minimized). File paths/sizes are treated as display-only strings.
- **Privacy:** No cookies, localStorage, or analytics in the surface. Render filenames (user content) are displayed but not logged by the surface.
- **Accessibility:** 44px touch targets (`--pt-touch-target` in `shared/common/styles.css`) on all buttons; ARIA labels on sections (`aria-label="Active processing"`, `aria-label="Queued renders"`, `aria-label="Completed renders"`, `aria-valuenow/valuemin/valuemax/valuetext` on progress bar); keyboard-navigable buttons; `prefers-reduced-motion: reduce` honored (existing `shared/common/styles.css` rule disables transitions/animations); focus-visible outlines preserved.

## 9. Observability

- **Logging:** Surface is pure presentational; no surface-level logging. Render errors propagate via callbacks to the consumer (root/orchestrator) which logs.
- **Metrics:** No custom metrics in the surface. Queue depth / active render count derivable from props at the consumer level if desired (out of scope).
- **Alerting:** None tied to the surface; it has no API dependency and no background work.
- **Accessibility observability:** ARIA roles/labels provide programmatic exposure for assistive tech; keyboard operability verified via unit tests.

## 10. Rollout Plan

- **Feature flag:** None required — queue is additive behind a new route/section; existing dashboard behavior unchanged. A future `QUEUE_ENABLED` flag could gate the mount at root entry if desired.
- **Staged rollout:**
  1. PR-1: scaffold package + token classes (docs + shared styles).
  2. PR-2: `surface_queue_component.tsx` + unit tests.
  3. PR-3: root wiring (alias/tsconfig/entry) + integration test.
  4. PR-4: e2e/acceptance tests + hardening.
- **Rollback:** Revert queue PRs; remove `@queue` alias and tsconfig entries; root falls back to dashboard-only. No data migration (no persisted state).
- **Merge method:** standard GitHub PR merge (head = feature branch, base = default branch); CI gate = `ci.yml: lint` + `ci.yml: python-tests` (web UI tests under `npm test -- --run` per AGENTS.md). No dependency on the absent `CONTRIBUTING.md` (Issue 5).

## 11. References

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Product scope, source of truth | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Priority progression | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | AES 7-layer architecture, import matrix | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| AGENTS.md | Operational guide, CI gate matches ci.yml | [AGENTS.md](../../AGENTS.md) |
| Reference UI | Glassmorphism render-queue HTML | /home/raka/Pictures/stitch_psd_timelapse_ui_overhaul/queue_minimal_clean_glassmorphism/code.html |
| Existing surface pattern | `surface_run_controls_component.tsx` (props-driven passive surface) | packages/run/src/surface_run_controls_component.tsx |
| Existing surface pattern | `surface_progress_bar_component.tsx` (progress from snapshot props) | packages/progress/src/surface_progress_bar_component.tsx |
| Existing surface pattern | `surface_config_output_component.tsx` (props interface) | packages/config/src/surface_config_output_component.tsx |
| Shell slot layout | `surface_shell_layout.tsx` slot composition pattern | packages/shell/surfaces/surface_shell_layout.tsx |
| Taxonomy types | `RunHandle`, `ProgressSnapshot`, `DashboardSnapshot`, `TERMINAL_STATES`, `IDLE_STATE` | packages/shared/api/taxonomy_shared_api_vo.ts |
| Contract aggregate | `IDashboardAggregate` | packages/shared/api/contract_dashboard_aggregate.ts |
| Styles | `--touch-target: 44px`, `.panel`, color tokens | packages/shared/common/styles.css |

## 12. Revision Summary

| Issue | Severity | Status | Resolution |
|-------|----------|--------|------------|
| 1. No data source for QueuedItem[] / CompletedItem[] | major | addressed | `queued`/`completed` declared as surface-local readonly prop types on `QueueSurfaceProps`; consumer assembles them; surface renders empty/placeholder lists until a backend queue exists (PRD PR-PSD-005, one active render at a time). No DashboardSnapshot field or IDashboardAggregate operation added. Documented in DS-QUEUE-003 and props contract. |
| 2. sizeBytes has no source type | major | addressed | `sizeBytes?: number` made optional on both `QueuedItem` and `CompletedItem`. Completed-item size sourced from `OutputMeta.size_bytes` (keyed by run_id, `GET /api/renders/{id}/output/meta`); queued-item size documented as unknown until backend queue exists, rendered as "—" when undefined. |
| 3. No aggregate operation for onPromote / onDownload | major | addressed | Action-callback contract scoped to `onPause`/`onCancel` only. `onPromote`/`onDownload` removed from `QueueSurfaceProps` and deferred until `IDashboardAggregate`/`DashboardRequest` gains promote/download operations (currently: setInputPath, setOutputPath, inspectPsd, start, cancel, retry, refreshOutput, dismissError). Play/Remove/Download buttons kept as deferred UI placeholders. PR-PSD-005 preserved. |
| 4. Timecode is not a field of ProgressSnapshot | major | addressed | Estimated remaining time ("~00:22") dropped. Telemetry row shows only `Frame current / total` plus `progress.message`. Timecode derivation (current/fps) documented as possible only if fps passed as an extra prop; ProgressSnapshot has no timecode/duration/fps and SystemConfig.fps is not exposed to surface. Documented in DS-QUEUE-005. |
| 5. CONTRIBUTING.md referenced but does not exist | minor | addressed | CONTRIBUTING.md citation removed from References table and Rollout Plan. Merge method described as standard GitHub PR merge (head = feature branch, base = default branch) with CI gate ci.yml: lint + ci.yml: python-tests, no dependency on absent document. |
| 6. outputPath typed non-nullable but video_path is nullable | minor | addressed | `CompletedItem.outputPath` typed `outputPath?: string` (optional) to reflect `RunResult.video_path: string | null`; Download button disabled when undefined/null. |
| 7. AES610 H3 sweep compliance (doc structure) | minor | addressed | Response: All non-DS H3s removed or converted to DS-prefixed H4s. `## Goals & Non-Goals` now uses `#### DS-QUEUE-007 Goals` and `#### DS-QUEUE-008 Non-Goals` instead of `### Goals` / `### Non-Goals`. `## Proposed Design` removed; all 13 subsections relocated under `## Design Requirements` as DS-prefixed H4s (`#### DS-QUEUE-009` through `#### DS-QUEUE-021`). Existing `## Design Requirements` H3s (`DS-QUEUE-001` … `DS-QUEUE-006`) converted to H4s. `## Alternatives Considered` H3s converted to DS-prefixed H4s (`#### DS-QUEUE-022` … `#### DS-QUEUE-024`). `## PR Plan` H3s converted to bold lead-ins without H3 headings. `## Overview`, `## Background & Motivation`, `## References` contain no H3s. All tables are template-sanctioned (References, Revision Summary) or located under `## Design Requirements`. |

## 13. Open Questions

1. **Integration option A (slot) vs B (standalone route):** Should `QueueSurface` be added as a `queueSlot` to `surface_shell_layout.tsx`'s `AppProps`, or mounted as an independent `#queue` route/section in `root_web_main_entry.ts`? Option A reuses the existing shell grid; option B keeps the queue visually separate. No strong preference from AES; either is compliant.
2. **Tailwind vs CSS custom properties:** The reference HTML uses Tailwind classes (`bg-white/10`, `backdrop-blur`, `hover:bg-white/09`, etc.), while the existing project uses CSS custom properties + `.panel` classes in `shared/common/styles.css`. Should the queue glass tokens be added to `shared/common/styles.css` (consistent with existing surfaces) or should the project adopt Tailwind for this surface? Design assumes CSS custom properties extended in `shared/common/styles.css`.
3. **Queued/completed data source:** `QueuedItem[]`/`CompletedItem[]` are surface-local prop types in this design. Should the consumer derive them from `RunHandle` history, or should a future taxonomy VO own them? No API currently exposes a multi-job queue list; this is a design assumption to validate.

## 14. Key Decisions

1. **New vertical slice `packages/queue/`** instead of extending `shell/`, to preserve AES702/AES705 vertical slicing and AES703 surface-folder purity.
2. **Single file `surface_queue_component.tsx`** with role `component` (AES102-allowed suffix), layer prefix `surface`, concern `queue`; stem is all-lowercase, 3 underscore-separated words (AES101).
3. **Passive surface (AES406):** receives queue state and action callbacks purely via props; no business logic, no orchestration, no polling. Action callbacks cross the boundary to the consumer which owns the contract aggregate.
4. **AES201 row 13 import compliance:** imports only taxonomy (`RunHandle`, `ProgressSnapshot`), optionally contract(aggregate) (`IDashboardAggregate`) and utility; forbids agent/contract(protocol)/capabilities/surface(hook|store|router|page|controller|command|entry|action|screen)/root.
5. **Composition via props (not store/hook):** because AES201 row 13 forbids `surface(component)` from importing `surface(hook|store)`, state flows down as props and actions flow up as callbacks — no cycles (AES205), no orphan (AES506, imported by consumer).
6. **Glass tokens as CSS custom properties** extending `packages/shared/common/styles.css` (existing token home, `--pt-touch-target: 44px`, `.pt-shell`/`.pt-header`/`.pt-main`/`.pt-grid` layout helpers), mirroring reference HTML classes (`.pt-glass`, `.pt-glass-card`, `.pt-glass-elevated`) adapted to PRD token names.
7. **Breakpoints:** Compact <1024px / Field Laptop 1024–1439px / Studio Desktop >=1440px.
8. **Tests flat under `packages/queue/tests/`** with AES103 prefixes covering contract/unit/integration/smoke/e2e/acceptance (AES704).

## 15. PR Plan

Break the design into concrete, ordered, independently mergeable PRs. Repo is read-only for this agent; these PRs are to be opened by the user/maintainers against the default branch.

**PR-1: Scaffold queue package + glass tokens in shared styles**

- **Title:** feat(queue): scaffold package and add glassmorphism tokens to shared styles
- **Affected files:**
  - `packages/queue/FRD.md` (new)
  - `packages/queue/BACKLOG.md` (new)
  - `packages/queue/DESIGN.md` (new, copy of this doc)
  - `packages/queue/tests/` directory (new, placeholder)
  - `packages/shared/common/styles.css` (edit: confirm `--pt-*` color/typography/radius/spacing tokens + `.pt-glass`, `.pt-glass-card`, `.pt-glass-elevated` classes are present; no `--queue-*` or `.glass-*` additions needed — tokens are shared)
- **Dependencies:** none
- **Description:** Establish the package skeleton and docs trio per AGENTS.md/ARCHITECTURE.md conventions. Add glassmorphism CSS custom properties and classes to `shared/common/styles.css` (utility layer, AES701-compliant). No root wiring yet, so independently mergeable without affecting the existing build.

**PR-2: `surface_queue_component.tsx` + unit tests**

- **Title:** feat(queue): add passive render-queue surface component
- **Affected files:**
  - `packages/queue/src/surface_queue_component.tsx` (new)
  - `packages/queue/tests/unit_queue_component.test.tsx` (new)
  - `packages/queue/tests/contract_queue_tokens.test.ts` (new)
- **Dependencies:** PR-1 (tokens)
- **Description:** Implement the passive `surface:component` surface exporting `QueueSurface` + `QueueSurfaceProps`, with QueueHeader, ActiveProcessing card, QueuedItem list, CompletedItem grid, progress bar + telemetry. Imports only taxonomy types + shared CSS → AES201 row 13 compliant. No business logic (AES406).

**PR-3: Root wiring (alias, tsconfig, entry mount)**

- **Title:** feat(queue): wire queue surface into root entries
- **Affected files:**
  - `packages/root_config_vite_entry.ts` (edit: add `@queue` alias)
  - `packages/root_tsconfig_entry.json` (edit: add `@queue/*` path + include entries)
  - `packages/root_web_main_entry.ts` (edit: add queue mount branch; assemble props from `DashboardSnapshot` + `IDashboardAggregate` callbacks)
  - `packages/shell/surfaces/surface_shell_layout.tsx` (edit: optional `queueSlot` to `AppProps`, if option A)
  - `packages/queue/tests/integration_queue_layout.test.tsx` (new)
  - `packages/queue/tests/smoke_queue_boot.test.tsx` (new)
- **Dependencies:** PR-1, PR-2
- **Description:** Register `@queue` Vite alias + tsconfig path. Mount `QueueSurface` in `root_web_main_entry.ts` (option A slot or option B route), assembling props from `useDashboard`/`DashboardSnapshot` and wiring callbacks to `IDashboardAggregate`/API consumer. Root (root layer, AES201 row 10) owns the contract aggregate; queue stays passive. Dashboard route unchanged.

**PR-4: Interaction tests + hardening**

- **Title:** test(queue): add e2e and acceptance tests for queue interactions
- **Affected files:**
  - `packages/queue/tests/e2e_queue_interaction.test.tsx` (new)
  - `packages/queue/tests/acceptance_queue_render_flow.test.tsx` (new)
- **Dependencies:** PR-3 (all surfaces + wiring present)
- **Description:** `e2e_` test asserting pause/cancel invoke the correct callbacks with correct arguments (play/remove/download deferred — Issue 3). `acceptance_` test asserting the queue reflects the run lifecycle (idle → processing → completed) and download is offered only for completed items. Completes AES704 test-suite coverage (all required prefixes present). CI gate: `ci.yml: lint` + `ci.yml: python-tests`.
