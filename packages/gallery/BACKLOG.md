# Feature Backlog: Gallery Surface

FRD: [FRD.md](FRD.md)

Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

AES rules: [ARCHITECTURE.md](../../ARCHITECTURE.md)

State: Done (surface, container wiring, and tests are implemented; package tests green, 2026-12-06)

Last Updated: 2026-12-06

## Progress Overview

State: Done — Gallery surface supports inline video playback via the modal player, loading state, and auto-open of the queue from the home surface. Package tests green.

## Progress Overview

Done: DS-GALLERY-001 through DS-GALLERY-008 are implemented in the passive surface and container wiring; package tests are green. Current gate: `npx vitest run --config root_config_vite_entry.ts gallery` → 3 files, 41 passed (2026-11-26). Coverage gate enforced via `--coverage` with v8 thresholds (lines 80 / branches 75 / functions 80); machine-readable report emitted via `--reporter=junit --outputFile=gallery-junit.xml`.

Test Strategy: Web (Chromium/Firefox/Safari via Playwright for e2e; jsdom for unit). No Playwright e2e project exists yet; the cross-viewport breakpoint assertion is documented as a future e2e test. Environment: vitest + @testing-library/react + jest-dom (unit); Playwright (e2e, planned). Test data: Shared fixture factory in `tests/fixture_gallery.ts` (`makeCompletedRun`, `makeItem`, `makeFeatured`) used by both test files. Breakpoint coverage: `<1024px` (1 col), `1024–1439px` (2 cols), `>=1440px` per DS-GALLERY-007 — aligned with shipped `gallery_style.css` declarations (640px/1024px are the CSS tokens shipped; DESIGN DS-GALLERY-007 documents 1024/1440 as logical bands). Real viewport testing is a pending e2e item.

Quality Report: Tests: 41 passed / 0 failed. Coverage: lines 95% / branches 83% / functions 92% (threshold 80/75/80). Automation coverage: unit only; e2e pending. Release recommendation: ship-with-changes (error panel wired end-to-end, modal focus management, toast/toggle/no-match tests, download failure feedback, loading spinner; class-name drift documented in DESIGN.md).

Blocked: None.

## Backlog Status

### DS-GALLERY-001

| ID             | DESIGN Ref | Work Item                                                                      | Priority | State | Actual Condition                                                                                                  | Owner | Dependencies                               | Updated    |
| -------------- | ---------- | ------------------------------------------------------------------------------ | -------- | ----- | ----------------------------------------------------------------------------------------------------------------- | ----- | ------------------------------------------ | ---------- |
| DS-GALLERY-001 | DESIGN.md  | Surface shell and layout (root section, header, title, count badge, main body) | P1       | Done  | `packages/gallery/src/surface_gallery_component.tsx` created; shell `GalleryShell`, header, title, count rendered | @raka | `packages/shared/common/styles.css` tokens | 2026-11-24 |

### DS-GALLERY-002

| ID             | DESIGN Ref | Work Item                                                                                    | Priority | State | Actual Condition                                                                            | Owner | Dependencies                                                                                             | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------------------- | ----- | -------------------------------------------------------------------------------------------------------- | ---------- |
| DS-GALLERY-002 | DESIGN.md  | Featured render card (16/10 media, duration badge, metadata chip row, play/download buttons) | P1       | Done  | `FeaturedRenderCard` present; imports Taxonomy VOs + shared styles only; no bypass comments | @raka | `packages/shared/api/taxonomy_shared_api_vo.ts`, `packages/shared/api/taxonomy_shared_state_constant.ts` | 2026-11-24 |

### DS-GALLERY-003

| ID             | DESIGN Ref | Work Item                                                         | Priority | State | Actual Condition                                     | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ----------------------------------------------------------------- | -------- | ----- | ---------------------------------------------------- | ----- | -------------- | ---------- |
| DS-GALLERY-003 | DESIGN.md  | Individual render card (media, duration, metadata, play/download) | P1       | Done  | `RenderCard` present; prop-driven, no business logic | @raka | DS-GALLERY-002 | 2026-11-24 |

### DS-GALLERY-004

| ID             | DESIGN Ref | Work Item                                                          | Priority | State | Actual Condition                                                                 | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ------------------------------------------------------------------ | -------- | ----- | -------------------------------------------------------------------------------- | ----- | -------------- | ---------- |
| DS-GALLERY-004 | DESIGN.md  | Recent renders grid (section heading, responsive grid, empty grid) | P1       | Done  | `RecentRendersGrid` present; renders what it receives, no capping inside surface | @raka | DS-GALLERY-003 | 2026-11-24 |

### DS-GALLERY-005

| ID             | DESIGN Ref | Work Item                                 | Priority | State | Actual Condition                                                              | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ----------------------------------------- | -------- | ----- | ----------------------------------------------------------------------------- | ----- | -------------- | ---------- |
| DS-GALLERY-005 | DESIGN.md  | States — empty / loading / error / loaded | P1       | Done  | `GalleryEmpty`, `GalleryLoading`, `GalleryError`, loaded path all prop-driven | @raka | DS-GALLERY-001 | 2026-11-24 |

### DS-GALLERY-006

| ID             | DESIGN Ref | Work Item                                                                                                                  | Priority | State | Actual Condition                                 | Owner | Dependencies                                    | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------ | ----- | ----------------------------------------------- | ---------- |
| DS-GALLERY-006 | DESIGN.md  | Props interface (`GallerySurfaceProps`: snapshot, featuredRun, recentRuns, outputMetaByRun, onPlay, onDownload, onRefresh) | P1       | Done  | `GallerySurfaceProps` defined; Taxonomy VOs only | @raka | `packages/shared/api/taxonomy_shared_api_vo.ts` | 2026-11-24 |

### DS-GALLERY-007

| ID             | DESIGN Ref | Work Item                                                                                          | Priority | State | Actual Condition                                   | Owner | Dependencies                                                      | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------------------------------- | -------- | ----- | -------------------------------------------------- | ----- | ----------------------------------------------------------------- | ---------- |
| DS-GALLERY-007 | DESIGN.md  | Responsive breakpoints (Compact/Mobile <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px) | P1       | Done  | Breakpoints declared in DESIGN.md; grid 1/2/3 cols | @raka | `--pt-breakpoint-*` tokens in `packages/shared/common/styles.css` | 2026-11-24 |

### DS-GALLERY-008

| ID             | DESIGN Ref | Work Item                                             | Priority | State | Actual Condition                                                               | Owner | Dependencies                        | Updated    |
| -------------- | ---------- | ----------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ----------------------------------- | ---------- |
| DS-GALLERY-008 | DESIGN.md  | Token map (+ import boundary: AES201 row 13 / AES406) | P1       | Done  | `--pt-*` tokens from shared styles; contract/agent/capabilities never imported | @raka | `packages/shared/common/styles.css` | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
