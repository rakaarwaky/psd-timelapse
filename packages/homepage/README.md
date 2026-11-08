# Homepage Feature Unit — Web UI

PSD Timelapse marketing landing surface. Static, unauthenticated, local-profile only (P2).

## Quick Start

No `package.json` — this unit is a folder under the single `psd-web` package (`packages/package.json` owns the workspace).

| Step | Action | Command |
|------|--------|---------|
| 1 | Install dependencies | `npm ci` |
| 2 | Run tests | `npm test -- --run` |
| 3 | Lint packages | `lint-arwaky-cli scan packages/` |

## Structure

```
packages/homepage/
├── FRD.md
├── BACKLOG.md
├── README.md
├── DESIGN.md
├── src/          # surface files (component/view/layout/router/store)
└── tests/        # test files (unit_/integration_/smoke_/acceptance_)
```

## AES Rules

- AES101/102: file stems `surface_homepage_<concern>_<role>.ext`, all-lowercase, ≥3 underscore-separated words.
- AES201 row 12/13: import-boundary matrix — router/store import taxonomy/utility/contract(aggregate) only; component/view/layout import taxonomy/utility + other component/view/layout surfaces only.
- AES205: no import cycles.
- AES406: passive/smart discipline — component/view/layout hold no business logic.
- AES506: no orphan surfaces — every surface file has an inbound import from its consumer.
- AES703: surface-folder purity — `homepage/` holds only homepage concern files.
- AES705: member-root placement — no `surface_*` at member root.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Design | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
