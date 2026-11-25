# DESIGN — Gallery Surface

## Design Overview

The gallery surface is a passive web component that renders a grid of completed timelapse renders: one featured render card plus a responsive recent-renders grid. It consumes Taxonomy view-model VOs (`DashboardSnapshot`, `RunResult`, `OutputMeta`) through props only — no business logic, no domain calls, no contract imports. Visual decisions resolve to shared `--pt-*` design tokens (Inter + JetBrains Mono typography, glassmorphism surfaces, 16/10 media aspect) defined in `packages/shared/common/styles.css`.

## Design Requirements

### DS-GALLERY-001: Surface shell and layout

| Variant      | Use case                                         | Token                        | Value                                      |
| ------------ | ------------------------------------------------ | ---------------------------- | ------------------------------------------ |
| Root section | Gallery page outer frame, `aria-label="Gallery"` | `pt-shell pt-gallery`          | `--pt-background`, `--pt-on-surface`       |
| Header       | Top bar with "GALLERY" title and completed count | `.gallery__header pt-header` | `--pt-surface-dim`, `--pt-outline-variant` |
| Title        | "GALLERY" headline, uppercase                    | `.gallery__title`            | `--pt-text-headline-sm`                    |
| Count badge  | "N completed" count, mono font                   | `.gallery__count`            | `--pt-font-mono`, `--pt-surface-lowest`    |
| Main body    | Contains cards and state panels                  | `.pt-main`                   | `--pt-background`                          |

### DS-GALLERY-002: Featured render card

| Variant           | Use case                                 | Token                              | Value                                 |
| ----------------- | ---------------------------------------- | ---------------------------------- | ------------------------------------- |
| Card              | Large featured render card (16/10 media) | `pt-gallery-featured`               | `--pt-radius-lg`                      |
| Media wrapper     | Video or placeholder, 16/10 aspect       | `.gallery__media`                  | `aspect-ratio 16/10`, overflow hidden |
| Video             | Render video playback                    | `.gallery__media-video`            | `controls`, `preload=none`            |
| Duration badge    | Bottom-left duration overlay             | `.gallery__duration`               | `--pt-font-mono`, code-path           |
| Metadata chip row | Input path, size, state                  | `.gallery__meta`                   | flex wrap, `--pt-font-mono`           |
| Play button       | Plays the featured render                | `.pt-glass`                        | `onPlay(runId)` callback              |
| Download button   | Downloads the featured render            | `.pt-glass`                        | `onDownload(runId)` callback          |

### DS-GALLERY-003: Individual render card

| Variant         | Use case                          | Token                          | Value                             |
| --------------- | --------------------------------- | ------------------------------ | --------------------------------- |
| Card            | Single render card in recent grid | `.gallery__card pt-glass-card` | `--pt-radius-md`, hover lift      |
| Media wrapper   | Video or placeholder, 16/10       | `.gallery__media`              | `aspect-ratio 16/10`              |
| Duration badge  | Bottom-left overlay               | `.gallery__duration`           | `--pt-font-mono`                  |
| Metadata        | Input path, size, state           | `.gallery__meta`               | `--pt-font-mono`                  |
| Play / Download | Action buttons                    | `.pt-glass`                    | `onPlay` / `onDownload` callbacks |

### DS-GALLERY-004: Recent renders grid

| Variant         | Use case               | Token                                           | Value                  |
| --------------- | ---------------------- | ----------------------------------------------- | ---------------------- |
| Section heading | "Recent Renders" label | `.gallery__recent pt-grid`, `.gallery__heading` | `--pt-text-body-md`    |
| Grid            | Responsive card grid   | `.gallery__grid`                                | `grid-cols` responsive |
| Empty grid      | No recent runs         | renders nothing / empty state                   | —                      |

### DS-GALLERY-005: States — empty / loading / error / loaded

| Variant | Use case                    | Token                                              | Value                           |
| ------- | --------------------------- | -------------------------------------------------- | ------------------------------- |
| Empty   | No completed renders        | `.gallery__empty pt-glass-card`, `role="status"`   | muted text, hint + Refresh      |
| Loading | Skeleton + spinner          | `.gallery__loading pt-glass-card`, `role="status"` | muted text                      |
| Error   | Error code/message + retry  | `.gallery__error pt-glass-card`, `role="alert"`    | `--pt-error`, `<code>` for code |
| Loaded  | Featured card + recent grid | `.gallery` shell + cards                           | all tokens above                |

### DS-GALLERY-006: Props interface

| Variant         | Use case                         | Token                                 | Value                               |
| --------------- | -------------------------------- | ------------------------------------- | ----------------------------------- |
| snapshot        | Canonical `DashboardSnapshot` VO | `GallerySurfaceProps.snapshot`        | Taxonomy VO, required               |
| featuredRun     | Optional featured `RunResult`    | `GallerySurfaceProps.featuredRun`     | `RunResult or null`                 |
| recentRuns      | Recent renders list              | `GallerySurfaceProps.recentRuns`      | `RunResult[] or null`               |
| outputMetaByRun | Output meta keyed by run_id      | `GallerySurfaceProps.outputMetaByRun` | `Record<string, OutputMeta or null>`|
| onPlay          | Play callback                    | `GallerySurfaceProps.onPlay`          | `(runId: string) => void`           |
| onDownload      | Download callback                | `GallerySurfaceProps.onDownload`      | `(runId: string) => void`           |
| onRefresh       | Refresh callback                 | `GallerySurfaceProps.onRefresh`       | `() => void`                        |

### DS-GALLERY-007: Responsive breakpoints

| Variant          | Use case                              | Token                            | Value           |
| ---------------- | ------------------------------------- | -------------------------------- | --------------- |
| Compact / Mobile | `< 640px`, single column, grid 1 col  | `--pt-breakpoint-compact`        | `< 640px`       |
| Field Laptop     | `640–1023px`, grid 2 cols             | `--pt-breakpoint-field-laptop`   | `640px–1023px`  |
| Studio Desktop   | `>= 1024px`, grid 3 cols              | `--pt-breakpoint-studio-desktop` | `>= 1024px`     |

> These bands match the shipped `packages/shared/common/styles.css` breakpoint declarations (640px / 1024px). DESIGN documents the logical token names; the CSS file carries the numeric thresholds.

### DS-GALLERY-008: Token map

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

## Reference

| Artifact     | Purpose                                         | Link                                     |
| ------------ | ----------------------------------------------- | ---------------------------------------- |
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md)                   |
| ROADMAP      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md)           |
| BACKLOG      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md)                 |
| ARCHITECTURE | Layer model and design rules                    | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
