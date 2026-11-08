# Homepage Feature Unit — Web UI

## Project Overview

PSD Timelapse marketing landing surface. Static, unauthenticated, local-profile only (P2). A single web UI feature unit for operating the PSD → MP4 pipeline's public-facing landing surface, organised under `packages/homepage/`. It is design-only in PR-1: component contracts, token map, layout blueprints, import-boundary compliance, and test mapping. No component source code beyond TypeScript interface/type sketches is produced in PR-1. Stack: Vite + TypeScript + React 19.

## Prerequisites

- Node 24+ and `npm ci` from the repo root.

## Quick Start

No `package.json` — this unit is a folder under the single `psd-web` package (`packages/package.json` owns the workspace).

| Step | Action | Command |
|------|--------|---------|
| 1 | Install dependencies | `npm ci` |
| 2 | Run tests | `npm test -- --run` |
| 3 | Lint packages | `lint-arwaky-cli scan packages/` |

## Reference

PRD.md wins on ambiguity. Architecture: this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| Design | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
