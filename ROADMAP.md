# ROADMAP — PSD Timelapse

## Progress Overview

The Rust workspace now carries the full PSD-to-MP4 pipeline: shared kernel, scripting, animator, compositor (EffectCraft adapter), job queue, and workspace layout. The TypeScript `packages/` tree and the Python `modules/` tree have been removed. Rendering is delegated to EffectCraft; the in-repo renderer crate is retired.

## Roadmap Status

### PR-shared-001: shared

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/shared/BACKLOG.md)    |

### PR-scripting-002: scripting

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/scripting/BACKLOG.md) |

### PR-animator-003: animator

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/animator/BACKLOG.md)  |

### PR-compositor-004: compositor

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/compositor/BACKLOG.md)|

### PR-job-005: job

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | In Progress                               |
| Backlog      | [BACKLOG.md](crates/job/BACKLOG.md)      |

### PR-workspace-006: workspace

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | In Progress                               |
| Backlog      | [BACKLOG.md](crates/workspace/BACKLOG.md) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| Architecture | System boundaries, layer rules, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |
