# Feature Backlog: Unified Studio + Queue + Gallery page

FRD: none (compact surface task)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

State: In Progress
Last Updated: 2026-11-19

## Progress Overview

Done: `packages/unified/src/surface_unified_component.tsx` — compact passive surface composing StudioLanding, QueueSurface, GallerySurface into one no-scroll viewport page. Compact CSS in `packages/shared/common/styles.css` (.pt-unified-*). Route `/unified` wired in `packages/root_web_main_entry.ts`.

## Backlog Status

| ID | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|-----------|----------|-------|------------------|-------|--------------|---------|
| UNIFIED-001 | Compact unified surface | P1 | Done | Studio + Queue + Gallery in one page, fixed heights, no page scroll | @raka | packages/studio, packages/queue, packages/gallery, packages/shared styles | 2026-11-19 |
| UNIFIED-002 | Compact CSS (no-scroll, fixed panels) | P1 | Done | .pt-unified-* rules added to shared styles.css | @raka | packages/shared/common/styles.css | 2026-11-19 |
| UNIFIED-003 | Route wiring /unified | P1 | Done | Added to root_web_main_entry.ts route resolution | @raka | root_web_main_entry.ts | 2026-11-19 |
| UNIFIED-004 | Unit tests | P1 | Done | unit_unified_component.test.tsx — 10 tests covering surface, callbacks, safeFeatured | @raka | vitest | 2026-11-19 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user goals, scope | [PRD.md](../../PRD.md) |
| Architecture | AES layer model and import matrix | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| Studio surface | StudioLanding passive surface | [studio/DESIGN.md](../../studio/DESIGN.md) |
| Queue surface | QueueSurface passive surface | [queue/DESIGN.md](../../queue/DESIGN.md) |
| Gallery surface | GallerySurface passive surface | [gallery/DESIGN.md](../../gallery/DESIGN.md) |
