# BACKLOG — Workspace

## Progress Overview

The workspace backlog tracks every feature unit across `modules/*` and `packages/*`. Each feature carries its own `FRD.md` + `BACKLOG.md` pair; this root file rolls them up by tier and current state so the team can see what is in progress, what is blocked, and what ships in v1.0.

Spec-only units (`auth`, `tenant`, `upload`, `jobs`) record FRD-only state as the intended v1.0 outcome.

## Backlog Status

| Feature | Tier | Spec | Backlog |
|---------|------|------|---------|
| `modules/scripting` | P0 | [FRD](modules/scripting/FRD.md) | [BACKLOG](modules/scripting/BACKLOG.md) |
| `modules/animator` | P0 | [FRD](modules/animator/FRD.md) | [BACKLOG](modules/animator/BACKLOG.md) |
| `modules/compositor` | P0 | [FRD](modules/compositor/FRD.md) | [BACKLOG](modules/compositor/BACKLOG.md) |
| `modules/renderer` | P0 | [FRD](modules/renderer/FRD.md) | [BACKLOG](modules/renderer/BACKLOG.md) |
| `modules/system` | P0 | [FRD](modules/system/FRD.md) | [BACKLOG](modules/system/BACKLOG.md) |
| `modules/shared` | P0 | [FRD](modules/shared/FRD.md) | [BACKLOG](modules/shared/BACKLOG.md) |
| `modules/cli` | P0 | [FRD](modules/cli/FRD.md) | [BACKLOG](modules/cli/BACKLOG.md) |
| `modules/api` | P1 | [FRD](modules/api/FRD.md) | [BACKLOG](modules/api/BACKLOG.md) |
| `packages/shared` | P2 | [FRD](packages/shared/FRD.md) | [BACKLOG](packages/shared/BACKLOG.md) |
| `packages/client` | P2 | [FRD](packages/client/FRD.md) | [BACKLOG](packages/client/BACKLOG.md) |
| `packages/config` | P2 | [FRD](packages/config/FRD.md) | [BACKLOG](packages/config/BACKLOG.md) |
| `packages/errors` | P2 | [FRD](packages/errors/FRD.md) | [BACKLOG](packages/errors/BACKLOG.md) |
| `packages/input` | P2 | [FRD](packages/input/FRD.md) | [BACKLOG](packages/input/BACKLOG.md) |
| `packages/jobs` | P2 | [FRD](packages/jobs/FRD.md) | [BACKLOG](packages/jobs/BACKLOG.md) |
| `packages/output` | P2 | [FRD](packages/output/FRD.md) | [BACKLOG](packages/output/BACKLOG.md) |
| `packages/progress` | P2 | [FRD](packages/progress/FRD.md) | [BACKLOG](packages/progress/BACKLOG.md) |
| `packages/run` | P2 | [FRD](packages/run/FRD.md) | [BACKLOG](packages/run/BACKLOG.md) |
| `packages/shell` | P2 | [FRD](packages/shell/FRD.md) | [BACKLOG](packages/shell/BACKLOG.md) |
| `packages/auth` | P3 | [FRD](packages/auth/FRD.md) | [BACKLOG](packages/auth/BACKLOG.md) |
| `packages/tenant` | P3 | [FRD](packages/tenant/FRD.md) | [BACKLOG](packages/tenant/BACKLOG.md) |
| `packages/upload` | P3 | [FRD](packages/upload/FRD.md) | [BACKLOG](packages/upload/BACKLOG.md) |

State: In Progress
Last Updated: 2026-10-11

### State definitions

| State | Meaning |
|---|---|
| Idea | Captured, not yet examined; no spec exists for it. |
| Refinement | Being specced; a human or spec decision is needed before work can start. |
| Ready | Specified enough to start; nobody has started it. |
| In Progress | Someone is in it now. |
| Blocked | Cannot proceed; name the blocker in Actual Condition. |
| In Review | PR open, awaiting review/CI. |
| QA | Implemented; awaiting a verification pass against recorded evidence. |
| Done | Evidenced complete — cite the command/commit/PR. |
| Released | Done and shipped in a release. A module (or subset of modules) may be released in isolation; a release cut does not require every module to be Done. |
| Deferred | Intentionally out of scope for now; revisit before the next release. |

### Actual Condition

- Done: `pytest modules/` → 558 passed and `ruff check modules/` clean at `b8a624d` (2026-09-15); mypy clean across every source tree — the Lint gate widened from scripting+shared to all `modules/*/src` plus both root entries at `c418256` (closes `WS-03`/`WS-04`); AES scan 0 violations, benches green separately (34 passed); dashboard verification closed the same day (`DASH-01`: 11 files / 49 tests, build OK); PRs #61–#66 all merged, `gh pr list --state open` empty. WP-11 added the missing CI gates at `9f4385a` and `b357cc5`: pip-audit next to bandit in `security`, a `dashboard` job (vitest + build), and `nightly.yml` for the GPU raster path and benchmark regression against `.github/benchmarks/baseline.json`.
- In Progress: None
- Blocked: None
- Next Action: `WS-06` (the runner-time half of CI setup), and landing `nightly.yml` on `main` so GitHub registers it — that is what unlocks the `WS-09`/`WS-13` runner-side proof. `WS-05` closed at `ba80ef3` (dead `pyrightconfig.json` deleted; mypy remains the sole type-check gate). `WS-14` closed at `104ed29`: whole-tree `ruff format` commit plus the `--check` gate step in the `lint` job. `WS-08` closed at `104ed29`: `main` now carries an active ruleset.

### Metrics

| Target Metric | Value |
|---|---|
| Backlog coverage | one FRD + one BACKLOG per feature unit |
| FRD-only spec units | `auth`, `tenant`, `upload`, `jobs` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| FRD | Per-feature functional requirements | [FRD.md](FRD.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Backlog tiers | Feature tiering and roll-up | this file |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
