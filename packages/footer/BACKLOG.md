# Feature Backlog: Web UI footer

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [ARCHITECTURE.md](../../ARCHITECTURE.md)

State: Spec (design-only PR-1); implementation pending PR-2/PR-3
Last Updated: 2026-11-09

## Progress Overview

Done: Footer surface source file created (design-only). `{DS-FOOTER-001}` through `{DS-FOOTER-004}` spec recorded in DESIGN.md.

Blocked: route wiring (PR-2) and tests (PR-3) not started.

## Backlog Status

### DS-FOOTER-001

| ID             | DESIGN Ref | Work Item                                                                    | Priority | State | Actual Condition                                                                                                    | Owner | Dependencies                                         | Updated    |
| -------------- | ---------- | ---------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------------------------------------------- | ----- | ---------------------------------------------------- | ---------- |
| DS-FOOTER-001  | DESIGN.md  | Footer shell (copyright block, quick links, system-status indicator)         | P1       | Spec  | `packages/footer/src/surface_footer_component.tsx` created; shell `Footer`, copyright, quick links, status indicator | @raka | `packages/shared/common/styles.css` tokens           | 2026-11-09 |

### DS-FOOTER-002

| ID             | DESIGN Ref | Work Item                                                                  | Priority | State | Actual Condition                                                                           | Owner | Dependencies   | Updated    |
| -------------- | ---------- | -------------------------------------------------------------------------- | -------- | ----- | ------------------------------------------------------------------------------------------ | ----- | ---------------- | ---------- |
| DS-FOOTER-002  | DESIGN.md  | Props interface (`FooterProps`: statusLabel, quickLinks, copyright)        | P1       | Spec  | `FooterProps` defined; Taxonomy VOs only                                                   | @raka | DS-FOOTER-001    | 2026-11-09 |

### DS-FOOTER-003

| ID             | DESIGN Ref | Work Item                                  | Priority | State | Actual Condition                                                             | Owner | Dependencies   | Updated    |
| -------------- | ---------- | ------------------------------------------ | -------- | ----- | ---------------------------------------------------------------------------- | ----- | ---------------- | ---------- |
| DS-FOOTER-003  | DESIGN.md  | States — empty / loaded                    | P1       | Spec  | `FooterEmpty`, `FooterLoaded` both prop-driven                               | @raka | DS-FOOTER-001    | 2026-11-09 |

### DS-FOOTER-004

| ID             | DESIGN Ref | Work Item                                  | Priority | State | Actual Condition                                                                 | Owner | Dependencies                        | Updated    |
| -------------- | ---------- | ------------------------------------------ | -------- | ----- | ------------------------------------------------------------------------------ | ----- | ----------------------------------- | ---------- |
| DS-FOOTER-004  | DESIGN.md  | Token map (+ import boundary: AES201 row 13 / AES406) | P1       | Spec  | `--pt-*` tokens from shared styles; contract/agent/capabilities never imported | @raka | `packages/shared/common/styles.css` | 2026-11-09 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
