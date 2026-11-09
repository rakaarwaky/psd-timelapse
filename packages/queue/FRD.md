# FRD — queue Feature Unit

**Audience:** Engineers and QA implementing the render queue surface in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`queue/` (`<corresponding module file>x`) surfaces the render queue: one active render at a time, plus placeholder queued and completed lists until a backend queue exists. It is a presentation surface; the unit decides nothing about the pipeline.

Included:

- A passive surface showing Active Processing, Queued, and Completed sections.
- Nullable `outputPath` on completed items (download disabled when unavailable).
- No timecode/estimated remaining time (ProgressSnapshot has no fps/duration fields).
- Glassmorphism styling from shared `--pt-*` tokens in `packages/shared/common/styles.css`.
- AES-compliant import boundary: taxonomy + shared CSS only (AES201 row 13).

Out of scope:

- A live multi-job queue (no backend queue API exists yet; PR-PSD-005 enforces one active render at a time).
- Promote/download/remove aggregate operations (deferred until IDashboardAggregate gains them — Issue 3).
- Hosted/tenant queue concerns (P3).

## Functional Requirements

### FR-QUEUE-001: Render queue surface

**Description:** The unit shall render a single surface with Active Processing, Queued, and Completed sections, driven entirely by props.

#### Business Logic

- Active section shows `active.run` + `active.progress`: state chip, percent progress bar, `Frame N / M`, and `progress.message`.
- Queued section renders `queued` items (empty/placeholder until a backend queue exists).
- Completed section renders `completed` items; each shows filename, duration, size, and a Download button disabled when `outputPath` is undefined/null.
- The surface computes no derived state; percent, terminal state, and download availability come from props.

#### Edge Cases

- `active` is null when idle (no processing run).
- `queued` and `completed` are empty arrays when no items exist.
- `outputPath` undefined/null disables the Download button.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall render a single surface with Active Processing, Queued, and Completed sections, driven entirely by props. |
| Business Rules | Active section shows `active.run` + `active.progress`: state chip, percent progress bar, `Frame N / M`, and `progress.message`. Queued section renders `queued` items (empty/placeholder until a backend queue exists). Completed section renders `completed` items; each shows filename, duration, size, and a Download button disabled when `outputPath` is undefined/null. The surface computes no derived state; percent, terminal state, and download availability come from props. |
| Edge Cases | `active` is null when idle (no processing run). `queued` and `completed` are empty arrays when no items exist. `outputPath` undefined/null disables the Download button. |
| Capability | Render queue surface with Active Processing, Queued, and Completed sections driven by props. |
| Protocol | none (passive surface; callbacks routed by consumer) |
| Method | `QueueSurface(props)` |
| Input | `QueueSurfaceProps` — `active`, `queued`, `completed`, `onPause`, `onCancel`, optional ARIA labels |
| Output | rendered queue UI (active card, queued list, completed grid) |
| Error | none surfaced by the surface; errors route via consumer callbacks |
| Event | click Pause → `onPause(runId)`, click Cancel → `onCancel(runId)` |
| Test | Queue surface renders active/queued/completed sections from props and disables Download when `outputPath` is undefined/null. |
| Metric | Render sections 3 |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Queue surface renders active/queued/completed sections from props and disables Download when `outputPath` is undefined/null. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Render sections 3 |

### FR-QUEUE-002: Passive surface contract

**Description:** The surface shall be passive per AES406: no business logic, no orchestration, no active domain logic.

#### Business Logic

- All data flows in via props; all actions flow out via callbacks (`onPause`, `onCancel`).
- No `DashboardSnapshot` field or `IDashboardAggregate` operation for a multi-job queue list is added.
- No polling, no store, no hook imports (AES201 row 13 forbids `surface(component)` importing `surface(hook|store)`).

#### Edge Cases

- None beyond FR-QUEUE-001 edge cases.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The surface shall be passive per AES406: no business logic, no orchestration, no active domain logic. |
| Business Rules | All data flows in via props; all actions flow out via callbacks (`onPause`, `onCancel`). No `DashboardSnapshot` field or `IDashboardAggregate` operation for a multi-job queue list is added. No polling, no store, no hook imports (AES201 row 13 forbids `surface(component)` importing `surface(hook, store)`). |
| Edge Cases | None beyond FR-QUEUE-001 edge cases. |
| Capability | Passive queue surface contract per AES406. |
| Protocol | none |
| Method | `QueueSurface(props)` |
| Input | queue state via `QueueSurfaceProps` |
| Output | pure presentational JSX |
| Error | none |
| Event | gesture → architectural action callback |
| Test | Passive surface mount executes no business logic, only renders props. |
| Metric | Business logic in surface 0 |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Passive surface mount executes no business logic, only renders props. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Business logic in surface 0 |

### FR-QUEUE-003: Glassmorphism styling

**Description:** The surface shall consume shared `--pt-*` design tokens and `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` classes from `packages/shared/common/styles.css` (utility layer, AES701-compliant), never redefining tokens locally (AES305).

#### Business Logic

- Colors, typography, radius, spacing, breakpoints, touch target, and motion all come from `--pt-*` tokens.
- Glassmorphism classes applied to queue sections/cards per the shared design system.
- Breakpoints: Compact <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px.

#### Edge Cases

- `prefers-reduced-motion: reduce` disables transitions/animations (existing shared rule).
- 44px touch target (`--pt-touch-target`) on all buttons.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The surface shall consume shared `--pt-*` design tokens and `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` classes from `packages/shared/common/styles.css`, never redefining tokens locally (AES305). |
| Business Rules | Colors, typography, radius, spacing, breakpoints, touch target, and motion all come from `--pt-*` tokens. Glassmorphism classes applied to queue sections/cards per the shared design system. Breakpoints: Compact <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px. |
| Edge Cases | `prefers-reduced-motion: reduce` disables transitions/animations. 44px touch target (`--pt-touch-target`) on all buttons. |
| Capability | Glassmorphism styling from shared `--pt-*` design tokens. |
| Protocol | none |
| Method | CSS custom property resolution |
| Input | `--pt-*` custom properties from shared styles |
| Output | glassmorphism queue UI |
| Error | none |
| Event | none |
| Test | Queue render applies shared `--pt-*` tokens and `.pt-glass` classes, no local token redefinitions. |
| Metric | Local token redefinitions 0 |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Queue render applies shared `--pt-*` tokens and `.pt-glass` classes, no local token redefinitions. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Local token redefinitions 0 |

### FR-QUEUE-004: AES import boundary compliance

**Description:** The queue surface shall import only taxonomy types (`RunHandle`, `ProgressSnapshot`) and shared CSS (utility), per AES201 row 13.

#### Business Logic

- Allowed: `react` (framework, exempt), taxonomy (`RunHandle`, `ProgressSnapshot`), optional contract(aggregate) (`IDashboardAggregate`), optional utility, `packages/shared/common/styles.css`.
- Forbidden: `agent`, `contract` (protocol), `capabilities`, `surface(hook|store|router|page|controller|command|entry|action|screen)`, `root`.

#### Edge Cases

- No new taxonomy VOs added for queue items; they remain surface-local prop types (AES401).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The queue surface shall import only taxonomy types (`RunHandle`, `ProgressSnapshot`) and shared CSS (utility), per AES201 row 13. |
| Business Rules | Allowed: `react` (framework, exempt), taxonomy (`RunHandle`, `ProgressSnapshot`), optional contract(aggregate) (`IDashboardAggregate`), optional utility, `packages/shared/common/styles.css`. Forbidden: `agent`, `contract` (protocol), `capabilities`, `surface(hook, store, router, page, controller, command, entry, action, screen)`, `root`. |
| Edge Cases | No new taxonomy VOs added for queue items; they remain surface-local prop types (AES401). |
| Capability | AES import boundary compliance for queue surface. |
| Protocol | none |
| Method | static import analysis |
| Input | none (import-boundary check) |
| Output | clean import graph (no cycles, AES205) |
| Error | lint-arwaky-cli import-matrix violation fails CI |
| Event | none |
| Test | Static import analysis confirms only taxonomy + shared CSS imported, zero forbidden layer imports. |
| Metric | Forbidden layer imports 0 |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Static import analysis confirms only taxonomy + shared CSS imported, zero forbidden layer imports. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Forbidden layer imports 0 |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Surface | Queue surface (layer `surface`, concern `queue`, role `component`) |
| Main export | `QueueSurface(props: QueueSurfaceProps): JSX.Element` |
| Props interface | `QueueSurfaceProps` (`active`, `queued`, `completed`, `onPause`, `onCancel`, optional ARIA labels) |
| Local view-models | `QueuedItem`, `CompletedItem` (surface-local, not persisted taxonomy VOs) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Design | Visual and interaction contract (queue surface section) | [DESIGN.md](DESIGN.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
