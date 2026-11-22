# Feature Backlog: Web UI queue

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-08

## Progress Overview

Done: none (PR-1 scaffold only; surface source and tests are PR-2+).
Blocked: FR-QUEUE-001/002/003 on `packages/queue/src/surface_queue_component.tsx` (PR-2).

## Backlog Status

### FR-QUEUE-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-001 | FR-QUEUE-001 | Render queue surface | P1 | Todo | FRD spec written; `packages/queue/src/surface_queue_component.tsx` does not exist yet (PR-2). | @raka | PR-2 (surface component), `packages/shared/common/styles.css` tokens | 2026-11-08 |

### FR-QUEUE-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-002 | FR-QUEUE-002 | Passive surface contract | P1 | Todo | Spec only; no surface implementation yet. | @raka | PR-2 (surface component) | 2026-11-08 |

### FR-QUEUE-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-003 | FR-QUEUE-003 | Glassmorphism styling | P1 | Todo | `--pt-*` tokens + `.pt-glass`/`.pt-glass-card`/`.pt-glass-elevated` classes confirmed in shared styles (this PR); surface styling in PR-2. | @raka | `packages/shared/common/styles.css` | 2026-11-08 |

### FR-QUEUE-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-004 | FR-QUEUE-004 | AES import boundary compliance | P1 | Todo | Spec only; surface not yet implemented, import graph not yet exercised. | @raka | PR-2 (surface component) | 2026-11-08 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
