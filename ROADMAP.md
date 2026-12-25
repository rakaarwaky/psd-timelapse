# ROADMAP — PSD Timelapse

## Progress Overview

The Rust workspace contains shared, scripting, animator, compositor, job, and workspace components, but they are not connected into an end-to-end PSD-to-MP4 pipeline. `job render` now invokes `effectcraft-cli render` on the prepared `.ecproj`; sequential execution and MP4 encoding settings in EffectCraft remain the open integration work. The TypeScript `packages/` tree and the Python `modules/` tree have been removed. The in-repo renderer crate is retired; the intended render and encoding owner is EffectCraft's render queue.

A requirement is Done only with executable passing evidence for its acceptance criteria or recorded manual UAT sign-off. Risks remain open while any related audit finding is unresolved.

## Roadmap Status

### PR-PSD-001: animator

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | In Progress — acceptance evidence incomplete |
| Backlog      | [BACKLOG.md](crates/animator/BACKLOG.md)  |

### PR-PSD-002: job

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | In Progress — acceptance evidence incomplete |
| Backlog      | [BACKLOG.md](crates/job/BACKLOG.md)      |

### PR-PSD-003: workspace

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P0                                        |
| State        | In Progress — acceptance evidence incomplete |
| Backlog      | [BACKLOG.md](crates/workspace/BACKLOG.md)  |

### PR-PSD-004: cli

Scope change: standalone render, scripting, animator, account and studio commands and JSON output were removed; scripting and animator remain debug subcommands. Job execution is not yet implemented.

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | In Progress — acceptance evidence incomplete |
| Backlog      | [BACKLOG.md](crates/cli/BACKLOG.md)      |

### PR-PSD-005: compositor

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | In Progress — acceptance evidence incomplete |
| Backlog      | [BACKLOG.md](crates/compositor/BACKLOG.md)|

### PR-PSD-006: scripting

| Aspect       | Detail                                    |
|--------------|-------------------------------------------|
| Priority     | P1                                        |
| State        | In Progress — acceptance evidence incomplete |
| Backlog      | [BACKLOG.md](crates/scripting/BACKLOG.md) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD      | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| Architecture | System boundaries, layer rules, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |
