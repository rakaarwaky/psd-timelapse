# DESIGN — CLI

## Design Overview

The CLI surface is a deterministic Rust binary (`psd-timelapse`) that parses process arguments, routes to one of four surface handlers (job, init, debug, help), and exits with a clean process code. All output is console-only: stderr for errors and human-readable diagnostics, stdout for structured results. The design is deliberately minimal — zero business logic, zero file I/O beyond args and exit status, and every command maps to an AES406 smart surface handler that delegates to the corresponding aggregate.

## Design Requirements

### DS-CLI-001: Command routing and surface dispatch

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Job | `psd-timelapse job <run\|render\|list\|status\|cancel> ...` | `cmd.job` | routes to `surface_job_command::run_job` |
| Init | `psd-timelapse init` | `cmd.init` | routes to `surface_init_command::run_init` |
| Debug | `psd-timelapse debug <scripting\|animator\|compositor> <psd>` | `cmd.debug` | routes to `surface_debug_command::run_debug` |
| Help | `psd-timelapse help` / `-h` / `--help` | `cmd.help` | prints usage and exits 0 |

| Job verb | Usage | Behavior |
|----------|-------|----------|
| `run` | `job run <input.psd>` | queues a new render job |
| `render` | `job render <job_id> [--format <mp4\|png-sequence>]` | renders a queued job via `effectcraft-cli`; `--format` defaults to `mp4`; `png-sequence` writes frames under `<output_dir>/frames/` |
| `list` | `job list` | lists all known jobs |
| `status` | `job status <job_id>` | live telemetry for a job |
| `cancel` | `job cancel <job_id>` | cancels a queued or running job |

### DS-CLI-002: Surface handler contract

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Signature | all handlers accept `Vec<String>` and return `i32` | `handler.sig` | `fn run_*(args: &[String]) -> i32` |
| Render | handlers render to stderr (errors) and stdout (progress) | `handler.output` | human-readable, no parsing; file side effects only via aggregates, and any I/O failure is reported like other errors |

### DS-CLI-003: Exit codes

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Success | command completed without error | `exit.ok` | `0` |
| Usage error | missing verb, unknown command, bad args | `exit.usage` | `1` |
| Runtime error | aggregate execution failed | `exit.runtime` | `1` |

### DS-CLI-004: Error message format

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Usage | `usage error: <detail>` | `err.usage` | prefixed, lowercase, to stderr |
| Runtime | `job error: <aggregate error>` | `err.runtime` | prefixed, to stderr |
| Debug | `debug [stage] error: <detail>` | `err.debug` | bracketed stage label, to stderr |

### DS-CLI-005: Structured output format

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Job run created | `job <id> queued\n  input:  <path>\n  output: <path>\n  next:   psd-timelapse job render <id> [--format mp4\|png-sequence]` | `out.job.run` | four lines, indent 2 spaces |
| Job rendered | `job <id> rendered -> <path>` | `out.job.render` | single line |
| Job list | `<id>  <status>  <input>` | `out.job.list` | three columns, status padded to 10 chars |
| Job status | `job <id>  stage=<stage>  progress=<N>%` | `out.job.status` | single line, key=value pairs |
| Job cancelled | `job <id> cancelled (status: <status>)` | `out.job.cancel` | single line |
| Debug manifest path | prints manifest path to stdout only | `out.debug.path` | stdout only, no prefix |

### DS-CLI-006: Help text

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Usage header | `usage: psd-timelapse <command> [options]` | `help.header` | one line, no trailing newline |
| Commands list | `job`, `init`, `debug`, `help` with one-line descriptions | `help.commands` | indented, blank line before/after |

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](../PRD.md) |
| BACKLOG.md   | Task tracking, epics, and implementation status | [BACKLOG.md](../BACKLOG.md) |
| ROADMAP.md   | Timeline, phasing, and dependencies             | [ROADMAP.md](../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infra     | [ARCHITECTURE.md](../ARCHITECTURE.md) |