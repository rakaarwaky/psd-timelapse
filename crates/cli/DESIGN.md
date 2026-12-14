# DESIGN — CLI Surface

## Design Overview

The CLI surface is the local operator boundary for PSD Timelapse. A human or a script invokes `psd-timelapse` with one command and optional flags; the process constructs a fresh container, executes exactly one command, and exits. All subcommands share the same dispatch shape — parse argv, validate the requested file, run the typed aggregate, print a deterministic result — so a script can call any command the same way and a human gets the same answer from the classic form and the interactive studio. Results print to stdout as indented JSON for machine consumption and human-readable text for terminal reading; the two views agree because both come from the same typed response VOs. The surface owns only presentation: it builds request VOs, prints response VOs, and maps failures to a stable exit code plus a shared error envelope. Business logic and controller state live in the feature aggregates.

## Design Requirements

### DS-CLI-001: Entry-point and dispatch contract

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Default command | Classic path (`render`, `job`, `debug`, `scripting`, `animator`, `account`, `init`, `studio`) | `entry.command` | One positional command plus flags; each dispatch handler owns its argument list |
| Unknown command | Unrecognized first positional | `entry.unknown` | `CliErrorCode::UnknownCommand` envelope, exit `2` |
| Help flag | `-h` or `--help` at top level | `entry.help` | Print the full usage block listing commands and flags, exit `0` |
| No arguments | Bare invocation | `entry.studio` | Launch the interactive studio (DS-CLI-005) |
| Extra positional | Second positional where one is expected | `entry.extra-positional` | Usage error naming the offending argument and the command's usage line, exit `2` |

### DS-CLI-002: Flag parsing and precedence

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Input flag | PSD source path (required) | `flag.input` | `-i` / `--input <path>`; applies to `render` |
| Output flag | Destination path override (optional) | `flag.output` | `-o` / `--output <path>`; applies to `render`, `debug cursor`, `debug mockup` |
| Debug frame | Target frame for debug renders | `flag.frame` | `-f` / `--frame <int>` (default `0`) |
| Config path | Render configuration file | `flag.config` | `--config <path>` or `--config=<path>`; precedence: explicit flag over `$PSD_TIMELAPSE_CONFIG`; absent value is usage error |
| Job ID | Target job for status/cancel | `flag.job-id` | `--id <run-id>`; applies to `job status`, `job cancel` |
| Wait flag | Poll progress until terminal | `flag.wait` | `--wait` on `render`; streams progress in terminal |
| JSON mode | Machine-readable stdout | `flag.json` | `-j` / `--json`; implicitly on for `job` subcommands |
| Contact sheet | Generate contact sheet strip | `flag.contact-sheet` | `--contact-sheet` on `debug mockup` |
| Unknown flag | Unrecognized `-` prefixed token | `flag.unknown` | Usage error naming the flag and the command usage, exit `2` |

### DS-CLI-003: Result envelope and exit codes

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Success | Command completes | `envelope.ok` | Exit `0`; human path prints summary text, JSON path prints the command's own JSON payload (no `{"ok": true}` wrapper) |
| Render start | Render accepted (active or queued) | `envelope.render-start` | Exit `0`; prints job ID; `--wait` polls until terminal (exit code mirrors render outcome: `0` completed, `1` otherwise) |
| Queued | Render queued behind active job | `envelope.render-queued` | Exit `0`; prints "Queued: waiting for active job to finish." |
| Usage / validation | Bad arguments or missing file | `envelope.usage` | Usage or missing-file error → exit `2`; JSON body carries `error.code` |
| Controller failure | System controller failure raised by aggregate | `envelope.controller` | Diagnostics resolves taxonomy code, message, and stage; exit `1` |
| Unexpected failure | Any other failure | `envelope.generic` | Wrapped as `execution-failed`, exit `1` |
| Interactive error | Studio menu action fails | `envelope.studio` | Print taxonomy code plus remediation hint; exit `1`, menu re-prompts |
| Interrupted | SIGINT/SIGTERM cancels active render | `envelope.interrupted` | Flushed CANCELLED evidence; exit `130`, `Interrupted` prose line |

### DS-CLI-004: Error taxonomy and remediation

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Usage error | Malformed arguments | `error.usage-error` | Message names the expected usage; remediation hint in studio path |
| Unknown command | First positional is not a dispatch key | `error.unknown-command` | Message names the unknown command; studio path prints hint |
| Missing file | Path operand does not exist or is not a file | `error.missing-file` | Message shows the path exactly as the CLI received it |
| Validation failed | Aggregate rejects the input | `error.validation-failed` | Wrapped from PSD validation failure; no stage field |
| Execution failed | Generic aggregate or pipeline failure | `error.execution-failed` | Stage populated when available (e.g. pipeline state stage) |

### DS-CLI-005: Interactive studio shell

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Banner | Studio header | `studio.banner` | Title "PSD Timelapse Interactive" framed with `=` rule; collapses to single line below 40 cols |
| Menu rows | Seven numbered actions plus exit | `studio.menu` | Row format: `N) LETTER description`; current PSD shown once as `Current PSD: <path>` under the banner |
| Session state | Current PSD retained across actions | `studio.session` | Current PSD tracked in session state; reused or re-asked across actions |
| Progress bar | Live render progress | `studio.progress` | One-line `[stage] percent% message` printed to the terminal with `\r` refresh (no bar widget in emitted output) |
| Path completion | Tab completion candidates | `studio.completion` | Directories and `*.psd` always complete; other files complete only once a prefix is typed |
| Error display | Menu action failure | `studio.error` | `! {code}: {message}` plus `-> hint` line keyed on taxonomy enum |
| Cancellation | User declines confirmation | `studio.cancel` | `i Render cancelled.` and exit `0`; `q`/`quit`/`cancel`/`back` exit the studio |

### DS-CLI-006: Per-PSD output layout

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Default root | Workspace init | `output.xdg-root` | `~/.local/share/psd-timelapse/` (XDG data home) |
| Per-PSD dir | Render outputs for one PSD | `output.psd-dir` | `<psd-name>/` under the XDG root |
| Manifest | Scripting or animator manifests | `output.manifest` | `<psd-name>/manifest/` |
| Log | Run log | `output.log` | `<psd-name>/log/` |
| Video | Final MP4 | `output.video` | `<psd-name>/<name>.mp4` |
| Override | Explicit `-o` path | `output.override` | User path replaces the automatic location; studio confirms with `-> label: path` |
| Workspace init | `.psdtimelapse` direct symlink | `output.workspace-init` | `init [target-dir]` creates the XDG layout plus a `.psdtimelapse` symlink and `.gitignore` entry |

### DS-CLI-007: Job queueing

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Queue on conflict | Second `render` while one is active | `queue.conflict` | New request appended to in-memory FIFO queue; returns queued handle with `queued=true` |
| Drain on completion | Active run reaches terminal state | `queue.drain` | Next queued job starts automatically when active run finishes |
| Cancel queued | `job cancel --id <queued-id>` | `queue.cancel` | Removes the job from the queue; returns `cancelled=true` |
| List all | `job list` | `queue.list` | Returns queued + active + terminal runs, oldest first |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
