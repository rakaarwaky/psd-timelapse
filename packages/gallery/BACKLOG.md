# Feature Backlog: Gallery Surface

FRD: [FRD.md](FRD.md)

Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

AES rules: [ARCHITECTURE.md](../../ARCHITECTURE.md)

State: Spec (design-only PR-1); implementation pending PR-2/PR-3

Last Updated: 2026-11-09

## Progress Overview

Done: Gallery surface file + design doc created (design-only). `{DS-GALLERY-001}` through `{DS-GALLERY-008}` spec recorded in DESIGN.md.

Blocked: route wiring (PR-2) and tests (PR-3) not started.

## Backlog Status

### DS-GALLERY-001

| ID             | DESIGN Ref | Work Item                                                                      | Priority | State | Actual Condition                                                                                                  | Owner | Dependencies                               | Updated    |
| -------------- | ---------- | ------------------------------------------------------------------------------ | -------- | ----- | ----------------------------------------------------------------------------------------------------------------- | ----- | ------------------------------------------ | ---------- |
| DS-GALLERY-001 | DESIGN.md  | Surface shell and layout (root section, header, title, count badge, main body) | P1       | Spec  | `packages/gallery/src/surface_gallery_component.tsx` created; shell `GalleryShell`, header, title, count rendered | @raka | `packages/shared/common/styles.css` tokens | 2026-11-09 |

### DS-GALLERY-002

| ID             | DESIGN Ref | Work Item                                                                                    | Priority | State | Actual Condition                                                                            | Owner | Dependencies                                                                                             | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------------------- | ----- | -------------------------------------------------------------------------------------------------------- | ---------- |
| DS-GALLERY-002 | DESIGN.md  | Featured render card (16/10 media, duration badge, metadata chip row, play/download buttons) | P1       | Spec  | `FeaturedRenderCard` present; imports Taxonomy VOs + shared styles only; no bypass comments | @raka | `packages/shared/api/taxonomy_shared_api_vo.ts`, `packages/shared/api/taxonomy_shared_state_constant.ts` | 2026-11-09 |

### DS-GALLERY-003

| ID             | DESIGN Ref | Work Item                                                         | Priority | State | Actual Condition                                     | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ----------------------------------------------------------------- | -------- | ----- | ---------------------------------------------------- | ----- | -------------- | ---------- |
| DS-GALLERY-003 | DESIGN.md  | Individual render card (media, duration, metadata, play/download) | P1       | Spec  | `RenderCard` present; prop-driven, no business logic | @raka | DS-GALLERY-002 | 2026-11-09 |

### DS-GALLERY-004

| ID             | DESIGN Ref | Work Item                                                          | Priority | State | Actual Condition                                                                 | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ------------------------------------------------------------------ | -------- | ----- | -------------------------------------------------------------------------------- | ----- | -------------- | ---------- |
| DS-GALLERY-004 | DESIGN.md  | Recent renders grid (section heading, responsive grid, empty grid) | P1       | Spec  | `RecentRendersGrid` present; renders what it receives, no capping inside surface | @raka | DS-GALLERY-003 | 2026-11-09 |

### DS-GALLERY-005

| ID             | DESIGN Ref | Work Item                                 | Priority | State | Actual Condition                                                              | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ----------------------------------------- | -------- | ----- | ----------------------------------------------------------------------------- | ----- | -------------- | ---------- |
| DS-GALLERY-005 | DESIGN.md  | States — empty / loading / error / loaded | P1       | Spec  | `GalleryEmpty`, `GalleryLoading`, `GalleryError`, loaded path all prop-driven | @raka | DS-GALLERY-001 | 2026-11-09 |

### DS-GALLERY-006

| ID             | DESIGN Ref | Work Item                                                                                                                  | Priority | State | Actual Condition                                 | Owner | Dependencies                                    | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------ | ----- | ----------------------------------------------- | ---------- |
| DS-GALLERY-006 | DESIGN.md  | Props interface (`GallerySurfaceProps`: snapshot, featuredRun, recentRuns, outputMetaByRun, onPlay, onDownload, onRefresh) | P1       | Spec  | `GallerySurfaceProps` defined; Taxonomy VOs only | @raka | `packages/shared/api/taxonomy_shared_api_vo.ts` | 2026-11-09 |

### DS-GALLERY-007

| ID             | DESIGN Ref | Work Item                                                                                          | Priority | State | Actual Condition                                   | Owner | Dependencies                                                      | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------------------------------- | -------- | ----- | -------------------------------------------------- | ----- | ----------------------------------------------------------------- | ---------- |
| DS-GALLERY-007 | DESIGN.md  | Responsive breakpoints (Compact/Mobile <1024px, Field Laptop 1024–1439px, Studio Desktop >=1440px) | P1       | Spec  | Breakpoints declared in DESIGN.md; grid 1/2/3 cols | @raka | `--pt-breakpoint-*` tokens in `packages/shared/common/styles.css` | 2026-11-09 |

### DS-GALLERY-008

| ID             | DESIGN Ref | Work Item                                             | Priority | State | Actual Condition                                                               | Owner | Dependencies                        | Updated    |
| -------------- | ---------- | ----------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ----------------------------------- | ---------- |
| DS-GALLERY-008 | DESIGN.md  | Token map (+ import boundary: AES201 row 13 / AES406) | P1       | Spec  | `--pt-*` tokens from shared styles; contract/agent/capabilities never imported | @raka | `packages/shared/common/styles.css` | 2026-11-09 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
