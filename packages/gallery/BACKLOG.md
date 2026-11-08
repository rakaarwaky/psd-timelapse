# Feature Backlog: Gallery Surface

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [ARCHITECTURE.md](../../ARCHITECTURE.md)
State: Done (design-only PR-1); implementation pending PR-2/PR-3
Last Updated: 2026-11-08

## Progress Overview

Done: Gallery surface file + design doc created (design-only). `{FR-GALLERY-001}` spec recorded.
Blocked: PR-2 route wiring and PR-3 tests not started.

## Backlog Status

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-GALLERY-001 | FR-GALLERY-001 | Passive gallery surface component (`surface_gallery_component.tsx`) + `GallerySurfaceProps` + component anatomy (GalleryShell, FeaturedRenderCard, RenderCard, RecentRendersGrid, GalleryEmpty, GalleryLoading, GalleryError) | P1 | Done | `packages/gallery/src/surface_gallery_component.tsx` created; imports Taxonomy VOs + shared styles only; states empty/loading/error/loaded prop-driven; no bypass comments | @raka | `packages/shared/api/taxonomy_shared_api_vo.ts`, `packages/shared/api/taxonomy_shared_state_constant.ts`, `packages/shared/common/styles.css` | 2026-11-08 |
| FR-GALLERY-002 | FR-GALLERY-002 | Gallery design document (`DESIGN.md`) copied from merged 4-surface design doc section 5 | P1 | Done | `packages/gallery/DESIGN.md` created | @raka | FR-GALLERY-001 | 2026-11-08 |
| FR-GALLERY-003 | FR-GALLERY-003 | Gallery backlog task tracking table (`BACKLOG.md`, nine-column schema) | P1 | Done | `packages/gallery/BACKLOG.md` created | @raka | FR-GALLERY-001 | 2026-11-08 |
| FR-GALLERY-004 | FR-GALLERY-004 | Wire gallery surface into shell route `/gallery`; composition root derives featured/recent runs from `DashboardSnapshot`; implements `onPlay`/`onDownload`/`onRefresh` callbacks | P2 | Blocked | Not started; surface file present; needs root wiring and `packages/shell/surfaces/surface_shell_layout.tsx` gallery slot | @raka | FR-GALLERY-001 | 2026-11-08 |
| FR-GALLERY-005 | FR-GALLERY-005 | Add integration tests for gallery surface states (empty/loading/error/loaded), responsive grid class mapping, prop rendering | P2 | Blocked | Not started; mirrors `packages/output/tests/integration_output_download.test.tsx` pattern | @raka | FR-GALLERY-001, FR-GALLERY-004 | 2026-11-08 |

## Reference

| Artifact | Purpose | Link |
|---|---|---|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
