# Feature Backlog: Web UI footer

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-25

## Progress Overview

State: Done — Footer surface component with copyright, quick links, and status dot. Package tests green: `npx vitest run --config root_config_vite_entry.ts footer` → 1 file, 14 passed (2026-11-25).
Blocked: None.

CI: Footer unit tests run under the `web-ui` job of `.github/workflows/ci.yml` via `npm test -- --run` (vitest glob `*/tests/**/*.test.ts?(x)` includes `packages/footer/tests/`); no separate footer CI step is needed. See Q-5 in the review issue.

Coverage target: 80% lines / 80% branches for the footer package (documented here; the shared vitest config lives at packages/root_config_vite_entry.ts, outside packages/footer/ scope). See FTR-S5-002.

## Backlog Status

### DS-FOOTER-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-FOOTER-001 | Footer shell | Footer shell variant with outer frame and inner container | P2 | Done | `.pt-footer` + `.pt-footer-inner` implemented | @raka | None | 2026-11-24 |

### DS-FOOTER-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-FOOTER-002 | Props interface | FooterProps with statusLabel, quickLinks, copyright | P2 | Done | Props interface with 3 required fields | @raka | DS-FOOTER-001 | 2026-11-24 |

### DS-FOOTER-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-FOOTER-003 | States | Empty state and loaded state handling | P2 | Done | `.pt-glass-card` with role="status" | @raka | DS-FOOTER-001 | 2026-11-24 |

### DS-FOOTER-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| DS-FOOTER-004 | Token map | Surface, brand, semantic, and typography tokens | P2 | Done | All tokens mapped from shared/src/common/styles.css | @raka | DS-FOOTER-001 | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
