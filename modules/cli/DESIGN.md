# DESIGN — CLI Developer Utility

> Visual and interaction contract. Tokens, scales, and component anatomy.
> Audience: designers, surface engineers, TUI developers.
> Condition: [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) (workspace) + each feature
> [BACKLOG.md](BACKLOG.md).

## Design Overview

The CLI Developer Utility module provides the command-line entry point for PSD Timelapse. It parses arguments, dispatches to feature subcommands (animator, api, renderer, system), and surfaces errors through a consistent envelope. The module is stateless by default; each invocation constructs a fresh container, wires dependencies, executes one command, and exits.

## Design Requirements

- One command per invocation; no persistent daemon or interactive session unless explicitly requested.
- Commands must validate input before mutating state; failures return a non-zero exit code and a structured error envelope.
- Surface commands must render to stdout in a machine-parseable format when `--json` is passed.
- All subcommands share the same dependency wiring pattern through their respective module containers.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
