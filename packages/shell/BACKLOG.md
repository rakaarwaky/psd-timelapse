# Feature Backlog: Web UI shell layout

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-24

## Progress Overview

Done: ShellLayout passive layout surface + unit tests + barrel export.
Blocked: None.

## Roll-up Verification

| Row | State | Evidence |
| --- | --- | --- |
| `packages/shell` | Done | `npx --yes node@24 ./node_modules/vitest/vitest.mjs --config root_config_vite_entry.ts --run shell/tests` → **12 passed**. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |

## Backlog Status

### FR-SHELL-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-SHELL-001 | FR-SHELL-001 | Scaffold shell package with layout surface + tests | P2 | Done | `packages/shell/src/surface_shell_layout.tsx` + `index.ts` + `tests/unit_shell_layout.test.tsx` | @raka | None | 2026-11-24 |
| FR-SHELL-002 | FR-SHELL-002 | Wire ShellLayout into root_web_main_entry.ts for queue/gallery/studio pages | P2 | Done | QueueRoot, GalleryRoot, StudioRoot use ShellLayout wrapper | @raka | FR-SHELL-001 | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
