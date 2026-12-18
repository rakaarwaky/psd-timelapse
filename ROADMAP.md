# ROADMAP — PSD Timelapse

## Progress Overview

The Rust workspace now carries the full PSD-to-MP4 pipeline: shared kernel, scripting, animator, compositor (EffectCraft adapter), job queue, and workspace layout. The TypeScript `packages/` tree and the Python `modules/` tree have been removed. Rendering is delegated to EffectCraft; the in-repo renderer crate is retired.

## Roadmap Status

### PR-PSD-001: animator

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/animator/BACKLOG.md)  |

### PR-PSD-002: job

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/job/BACKLOG.md)      |

### PR-PSD-003: workspace

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/workspace/BACKLOG.md)  |

### PR-PSD-004: cli

Scope change: standalone render, scripting, animator, account and studio commands and JSON output were removed; scripting and animator remain debug subcommands. Job execution is not yet implemented.

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/cli/BACKLOG.md)      |

### PR-PSD-005: compositor

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/compositor/BACKLOG.md)|

### PR-PSD-006: scripting

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | Done                                      |
| Backlog      | [BACKLOG.md](crates/scripting/BACKLOG.md) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD      | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| Architecture | System boundaries, layer rules, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |
