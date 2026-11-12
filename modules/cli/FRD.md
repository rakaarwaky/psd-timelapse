# FRD — CLI Transport Module

**Audience:** Engineers building the command-line surface over the scripting, system, animator, compositor, and renderer aggregates.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview
The CLI is a thin local surface over the existing Scripting, Animator, System, Compositor, and Renderer aggregates. It supports inspection, fixture diagnosis, manifest generation, and manual local pipeline runs. The CLI must not introduce alternate business logic or a second render controller.

## Functional Requirements

### FR-CLI-001: CLI command dispatch

**Description:** The CLI entrypoint parses command-line arguments, validates them, and either dispatches a supported subcommand or exits with a structured error.

#### Business Logic

- Unknown subcommand → exit non-zero with an error message.
- Missing required argument → exit non-zero with the offending flag named.
- Valid argument set → dispatch to the matching agent method.
- No protocol class is defined for the CLI module.

#### Edge Cases

- No arguments → print usage and exit non-zero.
- `-j` alias → write JSON to stderr as a notice.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | None defined |
| Method | `execute` |
| Input | Command-line arguments (string array) |
| Output | Dispatched subcommand result |
| Error | Exit non-zero with offending flag named |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Unknown subcommand | `cli --bogus` run | Exits non-zero with error message |
| Missing required argument | `cli render` without `--input` | Exits non-zero with flag named |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Unknown-subcommand exits non-zero | 100% |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `CLIOperator` |
| Aggregate | `CLIAggregate` |
| Method | `execute` |
| Request | `CLIRequestVO` |
| Response | `CLIResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| DESIGN.md | UI and component layout | [DESIGN.md](DESIGN.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
