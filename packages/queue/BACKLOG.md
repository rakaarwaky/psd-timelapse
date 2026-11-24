# Feature Backlog: Web UI queue

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-24

## Progress Overview

Done: FR-QUEUE-001 through FR-QUEUE-004 are implemented across the queue surface, container wiring, shared tokens, and import boundaries; package tests are green.
Blocked: None.

## Roll-up Verification

| Row | State | Evidence |
| --- | --- | --- |
| `packages/queue` | Done | `npx --yes node@24 ./node_modules/vitest/vitest.mjs --config root_config_vite_entry.ts --run queue/tests` → **98 passed**. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |

## Backlog Status

### FR-QUEUE-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-001 | FR-QUEUE-001 | Render queue surface | P1 | Done | Queue surface is implemented in `packages/queue/src/surface_queue_component.tsx` and exercised by component, flow, and container tests. | @raka | `packages/shared/common/styles.css` tokens | 2026-11-24 |

### FR-QUEUE-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-002 | FR-QUEUE-002 | Passive surface contract | P1 | Done | Queue state and event contracts are implemented in the passive surface and queue container; lifecycle and flow tests cover them. | @raka | FR-QUEUE-001 | 2026-11-24 |

### FR-QUEUE-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-003 | FR-QUEUE-003 | Glassmorphism styling | P1 | Done | Queue surface uses shared `--pt-*` tokens and glass styles; all 98 queue tests pass. | @raka | `packages/shared/common/styles.css` | 2026-11-24 |

### FR-QUEUE-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-QUEUE-004 | FR-QUEUE-004 | AES import boundary compliance | P1 | Done | Queue UI surface follows the shared UI import boundary; typecheck, production build, and queue tests pass. | @raka | FR-QUEUE-001 | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
