# Feature Backlog: Web UI home

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-24

## Progress Overview

Done: FR-HOME-001 scaffold and token map are implemented; all home surface, navigation, and smoke/acceptance tests pass.
Blocked: None.

## Roll-up Verification

| Row | State | Evidence |
| --- | --- | --- |
| `packages/home` | Done | `npx --yes node@24 ./node_modules/vitest/vitest.mjs --config root_config_vite_entry.ts --run home/tests` → **66 passed**. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |

## Backlog Status

### FR-HOME-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-HOME-001 | FR-HOME-001 | Scaffold home package + token map | P2 | Done | Home package, route/surface modules, shared token map, and tests are implemented; 66 package tests pass. | @raka | None | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
